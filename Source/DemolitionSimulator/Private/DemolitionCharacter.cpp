#include "DemolitionCharacter.h"
#include "DemolitionAudioSubsystem.h"
#include "DemolitionEconomy.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

ADemolitionCharacter::ADemolitionCharacter()
{
    PrimaryActorTick.bCanEverTick=true;
    GetCapsuleComponent()->InitCapsuleSize(36,90);
    GetCapsuleComponent()->SetCollisionResponseToChannel(DemolitionTrace,ECR_Ignore);
    Camera=CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPerson"));
    Camera->SetupAttachment(GetCapsuleComponent());
    Camera->SetRelativeLocation({2,0,72});
    Camera->bUsePawnControlRotation=true;
    Camera->SetFieldOfView(88);
    Grip=CreateDefaultSubobject<USceneComponent>(TEXT("HandSocket"));
    Grip->SetupAttachment(Camera);
    auto Part=[&](FName Name,USceneComponent* Parent)
    {
        auto* C=CreateDefaultSubobject<UStaticMeshComponent>(Name);
        C->SetupAttachment(Parent);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetCastShadow(false);
        C->SetOnlyOwnerSee(true);
        C->SetCanEverAffectNavigation(false);
        return C;
    };
    ToolMesh=Part("Tool",Grip);
    LeftHand=Part("LeftGlove",Camera);
    RightHand=Part("RightGlove",Grip);
    LeftArm=Part("LeftSleeve",Camera);
    RightArm=Part("RightSleeve",Camera);
    auto* M=GetCharacterMovement();
    M->JumpZVelocity=505;
    M->AirControl=.38f;
    M->GetNavAgentPropertiesRef().bCanCrouch=true;
    M->SetCrouchedHalfHeight(46);
    M->MaxWalkSpeed=620;
    M->MaxWalkSpeedCrouched=325;
    M->MaxAcceleration=3200;
    M->BrakingDecelerationWalking=2800;
    M->GroundFriction=10;
    M->BrakingFrictionFactor=1.5f;
    M->MaxStepHeight=52;
    M->SetWalkableFloorAngle(50);
}

void ADemolitionCharacter::BeginPlay()
{
    Super::BeginPlay();
    auto Load=[](const TCHAR* Key)
    {
        return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Demolition/Equipment/%s.%s"),Key,Key));
    };
    FistL=Load(TEXT("SM_Fist_L"));
    FistR=Load(TEXT("SM_Fist_R"));
    Holding=Load(TEXT("SM_Grip_R"));
    LeftArm->SetStaticMesh(Load(TEXT("SM_Forearm_L")));
    RightArm->SetStaticMesh(Load(TEXT("SM_Forearm_R")));
    auto* Save=GetGameInstance()->GetSubsystem<UDemolitionSaveSubsystem>();
    SetTool(Save->State ? Save->State->SelectedHandTool : 1);
}

void ADemolitionCharacter::SetTool(int32 Tier)
{
    if (Tier<1 || Tier>3) return;
    CurrentTier=Tier;
    const auto* Data=GetGameInstance()->GetSubsystem<UDemolitionSaveSubsystem>()->Catalog.Get();
    const bool Fists=Tier==1;
    ToolMesh->SetStaticMesh(Fists ? nullptr : Data->Equipment[Tier-1].Mesh.LoadSynchronous());
    ToolMesh->SetRelativeLocation({0,0,Tier==3 ? -10. : -8.});
    ToolMesh->SetRelativeRotation({0,90,0});
    ToolMesh->SetRelativeScale3D(FVector(Tier==3 ? .64 : .74));
    RightHand->SetStaticMesh(Fists ? FistR : Holding);
    LeftHand->SetStaticMesh(Fists ? FistL : Holding);
    LeftHand->SetRelativeScale3D(FVector(1,Fists ? 1 : -1,1));
    LeftHand->SetVisibility(Tier!=2);
    LeftArm->SetVisibility(Tier!=2);
    Pose(0,0);
}

void ADemolitionCharacter::Walk(float Ahead,float Side,bool Sprint)
{
    bSprint=Sprint && (Ahead || Side);
    GetCharacterMovement()->MaxWalkSpeed=bSprint ? 1100 : 620;
    AddMovementInput(GetActorForwardVector(),Ahead);
    AddMovementInput(GetActorRightVector(),Side);
}

void ADemolitionCharacter::OnStartCrouch(float Adjust,float Scaled)
{
    Super::OnStartCrouch(Adjust,Scaled);
    Eye+=Adjust; // Cancel the capsule centre change before easing the eye in world space.
}
void ADemolitionCharacter::OnEndCrouch(float Adjust,float Scaled)
{
    Super::OnEndCrouch(Adjust,Scaled);
    Eye-=Adjust;
}

void ADemolitionCharacter::Landed(const FHitResult& Hit)
{
    Landing=FMath::Clamp(float(-GetVelocity().Z/125),.4f,5.2f);
    LandAge=0;
    bJumpSpent=false;
    Super::Landed(Hit);
}

void ADemolitionCharacter::BufferJump()
{
    JumpWindow.Arm(GetWorld()->GetTimeSeconds(),JumpGrace);
    TryJump();
}

void ADemolitionCharacter::TryJump()
{
    const double Now=GetWorld()->GetTimeSeconds();
    auto* M=GetCharacterMovement();
    if (bJumpSpent || bIsCrouched || (!M->IsMovingOnGround() && (!M->IsFalling() || Now-LastGround>JumpGrace))) return;
    if (!JumpWindow.Take(Now)) return;
    bJumpSpent=true;
    LastGround=-10;
    LaunchCharacter(FVector(0,0,M->JumpZVelocity),false,true);
}

void ADemolitionCharacter::CancelAction()
{
    if (bCharging) GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Tension(-1);
    ChargeTime=Freeze=Kick=0;
    bJumpSpent=bCharging=bContact=bSprint=false;
    Elapsed=-1;
    AttackWindow.Until=JumpWindow.Until=LastGround=-1;
    StopJumping();
}

void ADemolitionCharacter::Charge(bool Pressed)
{
    if (CurrentTier!=3) return;
    if (Pressed && !Busy()) { bCharging=true; ChargeTime=0; }
    else if (!Pressed && bCharging)
    {
        bCharging=false;
        GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Tension(-1);
        Strike(true);
        ChargeTime=0;
    }
}

void ADemolitionCharacter::Strike(bool Heavy)
{
    if (!GetController() || bCharging) return;
    if (Busy())
    {
        if (!Heavy) AttackWindow.Arm(GetWorld()->GetTimeSeconds(),AttackGrace);
        return;
    }
    Elapsed=0;
    RecoveryRate=1;
    bContact=false;
    if (CurrentTier==1) bLeft=!bLeft;
    Swing.Reset(CurrentTier,Heavy && CurrentTier==3);
    const FName Set = CurrentTier==1 ? "Swing_Fist" : CurrentTier==2 ? "Swing_Wood" : Heavy ? "Swing_Heavy" : "Swing_Iron";
    GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("Swing",Set);
}

void ADemolitionCharacter::CalcCamera(float Dt,FMinimalViewInfo& Out)
{
    Super::CalcCamera(Dt,Out);
    const float Rebound=Kick*FMath::Exp(-14*KickAge)*FMath::Cos(29*KickAge);
    Out.Rotation.Pitch+=Rebound*1.65;
    Out.Rotation.Roll+=Rebound*(CurrentTier==1 && bLeft ? -1.18 : 1.18);
    Out.FOV-=FMath::Max(Rebound,0.f)*2.45f;
}

void ADemolitionCharacter::Pose(float P,float Bob)
{
    const bool Punch=CurrentTier==1;
    const float A=Punch ? .15f : .33f, B=Punch ? .39f : .49f;
    const float Wind=FMath::Clamp(P/A,0.f,1.f);
    const float Snap=FMath::Square(FMath::Clamp((P-A)/(B-A),0.f,1.f));
    const float Return=FMath::Clamp((P-B-.055f)/(1-B-.055f),0.f,1.f);
    const float Ease=FMath::Pow(1-Return,2.7f)*(1+2.7f*Return);
    const float Extension=Snap*Ease;
    const float Shoulder=(1-FMath::Square(1-Wind))*(1-Snap);
    const float Recoil=FMath::Sin(Return*PI*2)*Ease;
    const float T=GetWorld()->GetTimeSeconds();
    const FVector Idle(0,.58f*FMath::Sin(BobPhase)*Stride,Bob+.27f*FMath::Sin(2.7f*T));
    if (Punch)
    {
        auto Fist=[&](USceneComponent* Hand,bool Left)
        {
            const bool Active=Left==bLeft;
            const double Side=Left ? -1 : 1;
            const float E=Active ? Extension : -.11f*Extension;
            const float Draw=Active ? Shoulder : Extension*.47f;
            const float Hook=!Left && Active ? FMath::Sin(PI*E) : 0;
            const FVector Home(32,Side*17.8,-10.2);
            Hand->SetRelativeLocation(Home+Idle+FVector((Left?27:22)*E-5*Draw,Side*(-13.7*E+4.2*Hook+2*Draw),8*E+2*Hook-1.2*Draw));
            Hand->SetRelativeRotation(FRotator(12-9*E+Recoil*5,-Side*(18+(Left?3:23)*E-10*Draw),Side*(-28+19*E)));
        };
        Fist(LeftHand,true);
        Fist(Grip,false);
    }
    else
    {
        const float Raise=bCharging ? ChargeLevel() : (Swing.bHeavy && Elapsed>=0 ? 1-Snap : Shoulder*.73f);
        const float Tremor=bCharging ? FMath::Sin(T*87)*ChargeLevel() : 0;
        Grip->SetRelativeLocation(FVector(48+13*Extension-4*Raise,(CurrentTier==2 ? 29 : 23)-17*Extension+2*Raise,-19+7*Extension+5*Raise+Tremor*.23f)+Idle);
        Grip->SetRelativeRotation(FRotator(-39-57*Extension+24*Raise+7*Recoil+Tremor,-9-12*Extension,-12+18*Raise-10*Extension));
        if (CurrentTier==3)
        {
            LeftHand->SetRelativeLocation(Grip->GetRelativeTransform().TransformPosition({0,0,13.4}));
            LeftHand->SetRelativeRotation(Grip->GetRelativeRotation().Quaternion()*FRotator(0,61,-4).Quaternion());
        }
    }
    auto Sleeve=[&](UStaticMeshComponent* C,const FTransform& Hand,double Sign)
    {
        const FVector Wrist=Hand.TransformPosition({-5.75,0,0});
        const FVector Elbow=CurrentTier==3 && Sign<0 ? FVector(10,-30,-34) : FVector(1,Sign*29,-26);
        const FVector V=Wrist-Elbow;
        const FQuat R=FRotationMatrix::MakeFromXZ(V,Hand.GetUnitAxis(EAxis::Z)).ToQuat();
        C->SetRelativeTransform(FTransform(R,Wrist,FVector(V.Size()/34,1,1)));
    };
    Sleeve(RightArm,Grip->GetRelativeTransform(),1);
    if (CurrentTier!=2) Sleeve(LeftArm,LeftHand->GetRelativeTransform(),-1);
}

void ADemolitionCharacter::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!GetController()) return;
    const double Now=GetWorld()->GetTimeSeconds();
    const bool Ground=GetCharacterMovement()->IsMovingOnGround();
    if (Ground && !bJumpSpent) LastGround=Now;
    TryJump();
    const float Speed=GetVelocity().Size2D();
    Stride=FMath::FInterpTo(Stride,Ground ? FMath::Min(1.f,Speed/560.f) : 0.f,Dt,11.f);
    const float OldBob=BobPhase;
    BobPhase+=Ground ? Dt*Speed*.0145f : 0.f;
    auto* Audio=GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>();
    if (int32(OldBob/PI)!=int32(BobPhase/PI)) Audio->Cue("Step","Step",GetActorLocation());
    const float Bob=Stride*FMath::Sin(2*BobPhase);
    LandAge+=Dt;
    KickAge+=Dt;
    Eye=FMath::FInterpTo(Eye,bIsCrouched ? 34.f : 72.f,Dt,14.f);
    const float Sink=Landing*FMath::Sin(24*LandAge)*FMath::Exp(-10*LandAge);
    Camera->SetRelativeLocation({2,.83*Stride*FMath::Sin(BobPhase),Eye+Bob*.72-Sink+.13*FMath::Sin(Now*2.7)});
    Fov=FMath::FInterpTo(Fov,bSprint && Speed>620 ? 96.f : 88.f,Dt,7.f);
    Camera->SetFieldOfView(Fov);
    if (bCharging)
    {
        ChargeTime+=Dt;
        Audio->Tension(ChargeLevel());
        if (ChargeTime>=.75f) Charge(false);
    }
    // Only the first-person pose clock pauses. Input, movement and camera continue.
    const float Held=FMath::Min(Freeze,Dt);
    Freeze-=Held;
    const auto& Tool=UDemolitionCatalog::Tool(CurrentTier);
    if (Elapsed>=0) Elapsed+=(Dt-Held)*RecoveryRate;
    const float P=FMath::Clamp(Elapsed/Tool.CooldownS,0.f,1.f);
    if (Held<Dt) Pose(P,Bob);
    if (Elapsed<0) return;
    if (!bContact && P>=(CurrentTier==1 ? .385f : .485f))
    {
        bContact=true;
        auto* Site=GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>();
        const FVector Origin=Camera->GetComponentLocation();
        const FVector Forward=GetControlRotation().Vector();
        Site->Sweep(this,Origin,Origin+Forward*Tool.ReachCm,Swing);
        if (Swing.bConnected)
        {
            Freeze=Swing.bHeavy || Swing.bMajor ? .05f : .025f;
            // Pay for the frozen pose out of recovery, preserving the tool's strike cadence.
            const float Remaining=Tool.CooldownS-Elapsed;
            if (Remaining>Freeze) RecoveryRate=Remaining/(Remaining-Freeze);
            Kick=Swing.bHeavy ? 2.05f : .55f+CurrentTier*.26f;
            KickAge=0;
        }
    }
    if (P>=1 && Freeze<=0)
    {
        Elapsed=-1;
        if (AttackWindow.Take(Now)) Strike(false);
    }
}
