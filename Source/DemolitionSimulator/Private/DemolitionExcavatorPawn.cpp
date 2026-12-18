#include "DemolitionExcavatorPawn.h"
#include "DemolitionEconomy.h"
#include "DemolitionAudioSubsystem.h"
#include "DemolitionPlayerController.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

UDemolitionTrackMovement::UDemolitionTrackMovement()
{
    PrimaryComponentTick.bCanEverTick = true;
}

void UDemolitionTrackMovement::Brake()
{
    Speed = Throttle = Turn = 0;
    StopMovementImmediately();
}

void UDemolitionTrackMovement::TickComponent(float Dt, ELevelTick Kind, FActorComponentTickFunction* Function)
{
    Super::TickComponent(Dt,Kind,Function);
    if (ShouldSkipUpdate(Dt) || !UpdatedComponent || !PawnOwner || !PawnOwner->GetController()) return;
    StepTracks(Dt);
}

void UDemolitionTrackMovement::StepTracks(float Dt)
{
    if (!UpdatedComponent) return;
    const FVector At=UpdatedComponent->GetComponentLocation();
    FRotator Heading(0,UpdatedComponent->GetComponentRotation().Yaw+Turn*58.f*Dt,0);
    // Slew independently. An unsupported next step cancels translation only.
    MoveUpdatedComponent(FVector::ZeroVector,Heading,false);
    if (Speed*Throttle<0) Speed=0;
    Speed=FMath::FInterpConstantTo(Speed,Throttle*500.f,Dt,Throttle ? 750.f : 1100.f);
    const FVector Forward=Heading.Vector()*(Speed<0 ? -1 : 1);
    FVector Delta=Forward*FMath::Abs(Speed)*Dt;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(TrackFloor),false,GetOwner());
    const double MinZ=FMath::Cos(FMath::DegreesToRadians(42.));
    auto Ground=[&](FVector P,FHitResult& H)
    {
        return GetWorld()->LineTraceSingleByChannel(H,P+FVector(0,0,66),P-FVector(0,0,332),ECC_Visibility,Params)
            && H.ImpactNormal.Z>=MinZ-.0001;
    };
    if (Delta.IsNearlyZero())
    {
        Velocity=FVector::ZeroVector;
        UpdateComponentVelocity();
        return;
    }
    // Sample both ends in addition to the centre. On a 42 degree grade the
    // leading track contact is 181 cm higher than the centre, also in reverse.
    FHitResult Center,Lead,Tail,Hit;
    const FVector Probe=At+Delta;
    const bool Support=Ground(Probe,Center);
    const bool Front=Ground(Probe+Forward*202,Lead);
    const bool Rear=Ground(Probe-Forward*202,Tail);
    if (Support || (Front && Speed<0))
    {
        double Height=Support ? Center.ImpactPoint.Z : Lead.ImpactPoint.Z;
        if (Front && Lead.ImpactPoint.Z>Height && Lead.ImpactPoint.Z<=At.Z+3)
            Height=Lead.ImpactPoint.Z;
        if (Rear && Tail.ImpactPoint.Z>Height && Tail.ImpactPoint.Z<=At.Z+3)
            Height=Tail.ImpactPoint.Z;
        const double Rise=Height+56-At.Z;
        if (Rise>=-63 && Rise<=59)
        {
            if (Rise>0) SafeMoveUpdatedComponent(FVector(0,0,Rise),Heading,true,Hit);
            SafeMoveUpdatedComponent(Delta,Heading,true,Hit);
            if (Hit.IsValidBlockingHit())
            {
                if (Hit.Normal.Z>=MinZ-.0001) SlideAlongSurface(Delta,1-Hit.Time,Hit.Normal,Hit);
                else Speed=0;
            }
            if (Rise<0) SafeMoveUpdatedComponent(FVector(0,0,Rise),Heading,true,Hit);
            if (auto* Excavator=Cast<ADemolitionExcavatorPawn>(GetOwner()))
            {
                // Keep the collision box upright for safe pivots and pitch only the visible undercarriage.
                const double Grade=Front && Rear ? FMath::Atan2(Lead.ImpactPoint.Z-Tail.ImpactPoint.Z,404.) : 0.;
                const double Pitch=FMath::Clamp(FMath::RadiansToDegrees(Grade)*(Speed<0 ? -1 : 1),-42.,42.);
                const double Drop=FMath::Min(184.,Height-(Support ? Center.ImpactPoint.Z : Height));
                Excavator->Chassis->SetRelativeRotation(FRotator(Pitch,0,0));
                Excavator->Chassis->SetRelativeLocation({0,0,-55-Drop});
            }
        }
        else Speed=0;
    }
    else if (!Support) Speed=0;
    Velocity=(UpdatedComponent->GetComponentLocation()-At)/FMath::Max(Dt,SMALL_NUMBER);
    UpdateComponentVelocity();
}

ADemolitionExcavatorPawn::ADemolitionExcavatorPawn()
{
    PrimaryActorTick.bCanEverTick = true;
    Hull = CreateDefaultSubobject<UBoxComponent>(TEXT("TrackCollision"));
    SetRootComponent(Hull);
    Hull->InitBoxExtent(Extents());
    Hull->SetCollisionProfileName(TEXT("Pawn"));
    Hull->SetCollisionResponseToChannel(DemolitionTrace,ECR_Ignore);
    auto Joint = [&](FName Name, USceneComponent* Parent, FVector Offset)
    {
        auto* Node = CreateDefaultSubobject<USceneComponent>(Name);
        Node->SetupAttachment(Parent);
        Node->SetRelativeLocation(Offset);
        return Node;
    };
    Chassis = Joint("Chassis",Hull,{0,0,-55});
    Cab = Joint("Cab",Chassis,{0,0,100});
    Boom = Joint("Boom",Cab,{61,0,73.7});
    Stick = Joint("Stick",Boom,{380,0,0});
    Bucket = Joint("Bucket",Stick,{265,0,0});
    Seat = Joint("Seat",Cab,{28.2,-82.3,111});
    Entry = Joint("Entry",Cab,{60.4,-152,-70});
    Tracks = CreateDefaultSubobject<UDemolitionTrackMovement>(TEXT("TrackMovement"));
    Tracks->SetUpdatedComponent(Hull);
    Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Orbit"));
    Arm->SetupAttachment(Chassis);
    Arm->SetRelativeLocation({70,0,210});
    Arm->TargetArmLength = 960;
    Arm->bUsePawnControlRotation = true;
    Arm->bEnableCameraLag = true;
    Arm->CameraLagSpeed = 10;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("CabCamera"));
    Camera->SetupAttachment(Arm,USpringArmComponent::SocketName);
    Pose();
}

UPawnMovementComponent* ADemolitionExcavatorPawn::GetMovementComponent() const { return Tracks; }

void ADemolitionExcavatorPawn::BeginPlay()
{
    Super::BeginPlay();
    Assemble();
    Pose();
}

void ADemolitionExcavatorPawn::Assemble()
{
    auto* Data = GetGameInstance()->GetSubsystem<UDemolitionSaveSubsystem>()->Catalog.Get();
    const FLinearColor Yellow(.92f,.42f,.026f), Dark(.055f,.063f,.075f);
    auto Attach = [&](USceneComponent* Joint)
    {
        auto Ref = Data ? Data->VehicleMeshes.FindRef(Joint->GetFName()) : TSoftObjectPtr<UStaticMesh>();
        auto* Mesh = Ref.LoadSynchronous();
        if (!Mesh) return false;
        auto* Visual = NewObject<UStaticMeshComponent>(this);
        Visual->SetupAttachment(Joint);
        Visual->SetStaticMesh(Mesh);
        // UE Interchange maps glTF to (u,-v,h). Phase 2 joint frames use (v,u,h).
        Visual->SetRelativeRotation(FRotator(0,90,0));
        Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Visual->RegisterComponent();
        return true;
    };
    auto Box = [&](USceneComponent* Parent,FVector P,FVector Size,FLinearColor Color)
    {
        UDemolitionWorldSubsystem::Shape(this,Parent,"Cube",P,Size/100,Color);
    };
    if (!Attach(Chassis))
    {
        for (int32 Sign : {-1,1}) Box(Chassis,{0,Sign*102.,47},{400,70,94},Dark);
        Box(Chassis,{0,0,66},{305,180,65},Yellow);
    }
    if (!Attach(Cab))
    {
        Box(Cab,{-50,0,46},{312,255,92},Yellow);
        Box(Cab,{18,-83,151},{142,108,139},{.09f,.19f,.25f});
        Box(Cab,{18,-83,225},{154,118,13},Yellow);
    }
    if (!Attach(Boom)) Box(Boom,{190,0,0},{380,50,48},Yellow);
    if (!Attach(Stick)) Box(Stick,{132.5,0,0},{265,42,39},Yellow);
    if (!Attach(Bucket))
    {
        Box(Bucket,{41,0,20},{85,120,48},Dark);
        for (int32 I = -2; I <= 2; ++I) Box(Bucket,{89,26.*I,0},{32,12,12},Dark);
    }
}

void ADemolitionExcavatorPawn::Pose()
{
    Cab->SetRelativeRotation(FRotator(0,CabYaw,0));
    Boom->SetRelativeRotation(FRotator(BoomPitch,0,0));
    Stick->SetRelativeRotation(FRotator(StickPitch,0,0));
    Bucket->SetRelativeRotation(FRotator(BucketPitch,0,0));
}

FVector ADemolitionExcavatorPawn::Tooth(int32 Index) const
{
    return Bucket->GetComponentTransform().TransformPosition({105,51.*(Index-1),0});
}

void ADemolitionExcavatorPawn::ToggleManual()
{
    bManual=!bManual;
    GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>()->Message(bManual ? TEXT("手动液压   J/L · I/K · U/O · N/M") : TEXT("智能瞄准   鼠标指向目标，左键横扫"));
}

void ADemolitionExcavatorPawn::Zoom(float Delta)
{
    TargetLength=FMath::Clamp(TargetLength+Delta,500.f,2600.f);
}

void ADemolitionExcavatorPawn::Control(float Dt,float Yaw,float Lift,float Reach,float Curl)
{
    if (Busy()) return;
    const float Before=CabYaw;
    if (bManual)
    {
        CabYaw=FRotator::NormalizeAxis(CabYaw+Yaw*48*Dt);
        BoomPitch=FMath::Clamp(BoomPitch+Lift*32*Dt,-23.f,83.f);
        StickPitch=FMath::Clamp(StickPitch+Reach*46*Dt,-149.f,-5.f);
        BucketPitch=FMath::Clamp(BucketPitch+Curl*75*Dt,-110.f,65.f);
    }
    else
    {
        const FVector Sight=FRotator(0,GetControlRotation().Yaw,0).Vector();
        const float Goal=Chassis->GetComponentTransform().InverseTransformVectorNoScale(Sight).Rotation().Yaw;
        const float Diff=FMath::FindDeltaAngleDegrees(CabYaw,Goal);
        CabYaw=FRotator::NormalizeAxis(CabYaw+FMath::Clamp(Diff*(1-FMath::Exp(-5.3f*Dt)),-92.f*Dt,92.f*Dt));
    }
    Work=FMath::Clamp(FMath::Abs(FMath::FindDeltaAngleDegrees(Before,CabYaw))/FMath::Max(.001f,Dt*78)+
        (bManual ? FMath::Abs(Lift)+FMath::Abs(Reach)+FMath::Abs(Curl) : 0),0.f,1.f);
    Pose();
}

FVector ADemolitionExcavatorPawn::BoomTarget(FVector WorldPoint) const
{
    // Solve in the turret's parent frame. Both the pivot height and yaw axis
    // tilt with the tracks, even though the collision box stays upright.
    const FVector V=Chassis->GetComponentTransform().InverseTransformPosition(WorldPoint);
    return V-Cab->GetRelativeLocation()-FVector(0,0,Boom->GetRelativeLocation().Z);
}

float ADemolitionExcavatorPawn::Shortfall(FVector Point) const
{
    const FVector V=BoomTarget(Point);
    return FMath::Max(0.,FMath::Sqrt(FMath::Square(V.Size2D()-61)+V.Z*V.Z)-UDemolitionCatalog::Tool(4).ReachCm);
}

void ADemolitionExcavatorPawn::Solve(FVector Target)
{
    const FVector V=BoomTarget(Target);
    AimYaw=V.Rotation().Yaw;
    const double X=FMath::Max(95.,V.Size2D()-61), Z=V.Z;
    // Two-link analytic solution, collinear dipper and bucket at contact.
    constexpr double L1=380, L2=265+105;
    const double C=FMath::Clamp((X*X+Z*Z-L1*L1-L2*L2)/(2*L1*L2),-.994,.99996);
    const double Theta=-FMath::Acos(C);
    AimStick=FMath::RadiansToDegrees(Theta);
    AimBoom=FMath::RadiansToDegrees(FMath::Atan2(Z,X)-FMath::Atan2(L2*FMath::Sin(Theta),L1+L2*C));
    AimBucket=0;
}

void ADemolitionExcavatorPawn::Strike(bool Heavy)
{
    if (Busy() || !GetController() || GetWorld()->GetTimeSeconds()<NextStrike) return;
    NextStrike=GetWorld()->GetTimeSeconds()+UDemolitionCatalog::Tool(4).CooldownS;
    StartYaw=CabYaw; StartBoom=BoomPitch; StartStick=StickPitch; StartBucket=BucketPitch;
    AimYaw=CabYaw; AimBoom=BoomPitch; AimStick=StickPitch; AimBucket=BucketPitch;
    if (!bManual)
    {
        FVector Eye;
        FRotator Look;
        GetController()->GetPlayerViewPoint(Eye,Look);
        FHitResult Contact;
        const FVector Forward=FRotator(0,Look.Yaw,0).Vector();
        const FVector Base=Chassis->GetComponentLocation();
        FVector Target=Base+Forward*550+FVector(0,0,Heavy ? 12 : 155);
        if (GetWorld()->LineTraceSingleByChannel(Contact,Eye,Eye+Look.Vector()*5500,DemolitionTrace,
                FCollisionQueryParams(SCENE_QUERY_STAT(SmartTeeth),false,this)) &&
            ((Contact.ImpactPoint-Base)|Forward)>100 && (!Heavy || Shortfall(Contact.ImpactPoint)<1))
            Target=Contact.ImpactPoint;
        else if (!Heavy)
            Target.Z+=FMath::Clamp(620.*FMath::Tan(FMath::DegreesToRadians(Look.Pitch)),-130.,560.);
        if (Heavy)
        {
            FHitResult Ground;
            if (GetWorld()->LineTraceSingleByObjectType(Ground,Target+FVector(0,0,90),Target-FVector(0,0,1600),
                FCollisionObjectQueryParams(ECC_WorldStatic),FCollisionQueryParams(SCENE_QUERY_STAT(ImpactFloor),false,this)))
                Target.Z=FMath::Clamp(Ground.ImpactPoint.Z+12,Base.Z-55,Base.Z+100);
            else Target.Z=Base.Z+12;
        }
        Solve(Target);
        if (FParse::Param(FCommandLine::Get(),TEXT("UpgradeA")))
            UE_LOG(LogTemp,Display,TEXT("DSA_SOLVE heavy=%d point=%s aim=[%.1f,%.1f,%.1f]"),Heavy,*Target.ToString(),AimYaw,AimBoom,AimStick);
    }
    else if (Heavy)
    {
        AimBoom=15; AimStick=-76; AimBucket=-22;
    }
    Swing.Reset(4,Heavy);
    Time=0;
    for (int32 I=0; I<3; ++I) Prev[I]=Tooth(I);
}

void ADemolitionExcavatorPawn::StopWork()
{
    Time=-1;
    Tracks->Brake();
    Work=0;
    if (bSounding) GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Vehicle(nullptr,0,0,0);
    bSounding=false;
}

void ADemolitionExcavatorPawn::ResetPose()
{
    StopWork();
    Chassis->SetRelativeLocationAndRotation({0,0,-55},FRotator::ZeroRotator);
    CabYaw=0; BoomPitch=33; StickPitch=-103; BucketPitch=-40;
    Pose();
}

void ADemolitionExcavatorPawn::ToggleWideView()
{
    bWideView=!bWideView;
    TargetLength=bWideView ? 2260.f : 960.f;
    Arm->SetRelativeLocation(bWideView ? FVector(270,0,640) : FVector(70,0,210));
    Camera->SetFieldOfView(bWideView ? 88.f : 90.f);
}

void ADemolitionExcavatorPawn::CalcCamera(float Dt,FMinimalViewInfo& Out)
{
    Super::CalcCamera(Dt,Out);
    const float Kick=FMath::Exp(-8*Rumble)*(Swing.bHeavy ? 3.8f : 2.f);
    Out.Rotation.Pitch+=Kick*FMath::Cos(42*Rumble);
    Out.Rotation.Roll+=Kick*.71f*FMath::Sin(58*Rumble);
    Out.FOV-=Kick*.82f;
}

void ADemolitionExcavatorPawn::Tick(float Dt)
{
    Super::Tick(Dt);
    Rumble+=Dt;
    Arm->TargetArmLength=FMath::FInterpTo(Arm->TargetArmLength,TargetLength,Dt,8.f);
    auto* Audio=GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>();
    auto* PC=Cast<ADemolitionPlayerController>(GetController());
    if (PC && !PC->bMenu)
    {
        const float Drive=FMath::Clamp(FMath::Abs(Tracks->Speed)/500+.47f*FMath::Abs(Tracks->Turn),0.f,1.f);
        const float Hydraulic=Busy() ? .93f : Work;
        Load=FMath::FInterpTo(Load,FMath::Max(Drive,Hydraulic*.88f),Dt,5.f);
        Audio->Vehicle(Hull,Load,Drive,Hydraulic);
        bSounding=true;
    }
    else if (bSounding) StopWork();
    if (!Busy()) return;
    auto* World=GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>();
    const float Duration=UDemolitionCatalog::Tool(4).CooldownS;
    const float Old=Time/Duration;
    Time+=Dt;
    const float P=FMath::Min(1.f,Time/Duration);
    const bool Heavy=Swing.bHeavy;
    const bool Connected=Swing.bConnected;
    const float Wind=FMath::SmoothStep(0.f,.31f,P);
    const float Snap=FMath::Square(FMath::Clamp((P-.31f)/.29f,0.f,1.f));
    const float Follow=FMath::SmoothStep(.60f,.75f,P);
    const float Back=FMath::SmoothStep(.76f,1.f,P);
    const float Arc=Wind*(1-Snap)*(1-Back);
    const float Aim=Wind*(1-Back);
    CabYaw=FRotator::NormalizeAxis(StartYaw+FMath::FindDeltaAngleDegrees(StartYaw,AimYaw)*Aim+
        (Heavy ? 0.f : -27*Arc+24*Follow*(1-Back)));
    BoomPitch=FMath::Lerp(StartBoom,AimBoom,Aim)+(Heavy ? 38 : 8)*Arc;
    StickPitch=FMath::Lerp(StartStick,AimStick,Aim)+(Heavy ? 14 : 7)*Arc;
    BucketPitch=FMath::Lerp(StartBucket,AimBucket,Aim)+17*Arc-14*Follow*(1-Back);
    Pose();
    for (int32 I=0; I<3; ++I)
    {
        const FVector Now=Tooth(I);
        if (P>=.31f && Old<.76f) World->Sweep(this,Prev[I],Now,Swing);
        Prev[I]=Now;
    }
    if (Heavy && Old<.60f && P>=.60f)
    {
        const FVector Site=Tooth(1);
        if (FParse::Param(FCommandLine::Get(),TEXT("UpgradeA")))
            UE_LOG(LogTemp,Display,TEXT("DSA_TOOTH %s hit=%d"),*Site.ToString(),Swing.Hit.Num());
        World->Shock(this,Site,Swing,UDemolitionCatalog::Tool(4).RadiusCm*1.8f);
        Rumble=0;
        Audio->Cue("Excavator","Excavator_Bucket",Site);
    }
    else if (!Heavy && !Connected && Swing.bConnected)
    {
        Rumble=0;
        Audio->Cue("Excavator","Excavator_Bucket",Tooth(1));
    }
    if (P>=1) Time=-1;
}
