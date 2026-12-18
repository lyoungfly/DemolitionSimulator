#include "DemolitionWorldSubsystem.h"
#include "DemolitionEconomy.h"
#include "DemolitionAudioSubsystem.h"
#include "DestructibleAssetActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/WorldSettings.h"
#include "GameFramework/PlayerController.h"

TStatId UDemolitionWorldSubsystem::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UDemolitionWorldSubsystem, STATGROUP_Tickables);
}

void UDemolitionWorldSubsystem::Bind(UDemolitionEconomyComponent* Component)
{
    // Start loading shard geometry with the level, before the first impact.
    if (FApp::CanEverRender() && !IsRunningCommandlet() && GetWorld()->IsGameWorld()) PrimeEffects();
    if (Economy) Economy->OnPayout.RemoveAll(this);
    Economy = Component;
    Economy->OnPayout.AddUObject(this,&UDemolitionWorldSubsystem::OnPaid);
    if (GetWorld()->HasBegunPlay() && FApp::CanEverRender()) PrimeEffects();
    Earned = 0;
    for (const auto& Pair : Roots)
    {
        if (!Pair.Value.IsValid()) continue;
        Earned += Economy->Progress(Pair.Key).PaidGold;
        Pair.Value->Restore();
    }
}

bool UDemolitionWorldSubsystem::RegisterRoot(ADestructibleAssetActor* Root)
{
    if (!Root || Root->StableId.IsNone() || !Root->Spec.IsValidSpec()) return false;
    const FName Id = Root->StableId;
    if (const auto* Existing = Roots.Find(Id))
    {
        if (Existing->IsValid()) return Existing->Get() == Root;
    }
    else
    {
        ContractValue += Root->Spec.ValueGold;
        if (Economy) Earned += Economy->Progress(Id).PaidGold;
    }
    Roots.Add(Id,Root);
    return true;
}

void UDemolitionWorldSubsystem::Message(const FString& Text, float Seconds)
{
    Notice = Text;
    NoticeEnd = GetWorld()->GetTimeSeconds()+Seconds;
}

void UDemolitionWorldSubsystem::OnPaid(FName Id, int64 Gold)
{
    const double Now = GetWorld()->GetTimeSeconds();
    Earned += Gold;
    if (Now >= ComboEnd) { Combo = 0; ComboGold = 0; }
    ++Combo;
    ComboGold += Gold;
    auto* Audio=GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>();
    Audio->Cue("Cash",Gold>=500 ? "UI_Treasure" : "UI_Cash",{},1.f+FMath::Min(Combo-1,14)*.04f);
    ComboEnd = Now + ComboWindow;
    if (Popups.Num() && Now - Popups.Last().Start < .1) Popups.Last().Gold += Gold;
    else Popups.Add({Gold,Now});
    if (Earned == ContractValue) Message(TEXT("拆除完成   本区全部价值已收回"),5);
}

bool UDemolitionWorldSubsystem::AimHand(AActor* User,FVector Eye,FVector Aim,int32 Tier,FHitResult& Hit) const
{
    const auto& T=UDemolitionCatalog::Tool(Tier);
    FCollisionQueryParams Q(SCENE_QUERY_STAT(HandFocus),false,User);
    // Prefer the pixel under the reticle. The outer rim of the assist sphere ends at reach.
    if (GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+Aim*T.ReachCm,DemolitionTrace,Q))
        return Cast<ADestructibleAssetActor>(Hit.GetActor())!=nullptr;
    FHitResult Side;
    if (!GetWorld()->SweepSingleByChannel(Side,Eye,Eye+Aim*(T.ReachCm-T.RadiusCm),
        FQuat::Identity,DemolitionTrace,FCollisionShape::MakeSphere(T.RadiusCm),Q) ||
        !Cast<ADestructibleAssetActor>(Side.GetActor())) return false;
    const auto V=Side.ImpactPoint-Eye;
    if ((V|Aim)<0 || V.Size()>T.ReachCm+.1) return false;
    FHitResult Block;
    if (GetWorld()->LineTraceSingleByChannel(Block,Eye,Side.ImpactPoint,DemolitionTrace,Q) &&
        Block.GetActor()!=Side.GetActor()) return false;
    Hit=Side;
    return true;
}

void UDemolitionWorldSubsystem::Confirm(ADestructibleAssetActor* Root,FDemolitionSwing& Swing,int32 Before)
{
    const bool Broke=Before<10000 && Economy->Progress(Root->StableId).DamageBP==10000;
    if (!Swing.bConnected || Broke)
    {
        LastContact=Root;
        ContactEnd=GetWorld()->GetTimeSeconds()+.68;
        bShatter=Broke;
        MarkerEnd=GetWorld()->GetTimeSeconds()+(Broke ? .25 : .16);
    }
    Swing.bConnected=true;
    Swing.bMajor|=Broke && (Root->Spec.MinTier>=3 || Root->Spec.ValueGold>=1000);
}

void UDemolitionWorldSubsystem::Sweep(AActor* User, const FVector& From, const FVector& To, FDemolitionSwing& Swing)
{
    if (!Economy || !Economy->Account || !Economy->Account->Owns(Swing.Tier)) return;
    const auto& Tool = UDemolitionCatalog::Tool(Swing.Tier);
    if (Swing.Hit.Num() >= Tool.MaxTargets) return;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(DemolitionSweep),false,User);
    FHitResult Hit;
    const FVector Dir = (To-From).GetSafeNormal(UE_SMALL_NUMBER,User->GetActorForwardVector());
    if (Tool.Tier==4)
    {
        if (!GetWorld()->SweepSingleByChannel(Hit,From,To,FQuat::Identity,DemolitionTrace,FCollisionShape::MakeSphere(68.f),Query)) return;
    }
    else if (!AimHand(User,From,Dir,Tool.Tier,Hit)) return;
    auto* Root = Cast<ADestructibleAssetActor>(Hit.GetActor());
    if (!Root || Swing.Hit.Contains(Root->StableId)) return;
    Swing.Hit.Add(Root->StableId);
    const int32 Before=Economy->Progress(Root->StableId).DamageBP;
    const float Force = Swing.bHeavy ? Tool.HeavyMultiplier : 1.f;
    if (Root->Impact(Tool.Tier,FMath::RoundToInt(Tool.BaseDamage*Force),Hit.ImpactPoint,Dir,
                     Tool.ImpulseKgCmPerS,Hit.GetComponent()))
    {
        Confirm(Root,Swing,Before);
        // A descending tooth can touch a ledge long before the ground. Emit the
        // slam wave only at bottom dead centre, never twice on the way down.
        if (Tool.MaxTargets>1 && !(Tool.Tier==4 && Swing.bHeavy))
            Shock(User,Hit.ImpactPoint-Dir*2,Swing,Tool.RadiusCm*(Swing.bHeavy ? 1.8f : 1.f));
    }
}

void UDemolitionWorldSubsystem::Shock(AActor* User, FVector Point, FDemolitionSwing& Swing, float Radius)
{
    if (!Economy || !Economy->Account || !Economy->Account->Owns(Swing.Tier) || Radius <= 0) return;
    const auto& Tool = UDemolitionCatalog::Tool(Swing.Tier);
    if (Swing.bHeavy && !Swing.bShockSent)
    {
        Swing.bShockSent = true;
        FAssetSpec Spark;
        Spark.Profile = "M";
        Burst(Spark,Point,FVector::UpVector,true);
    }
    FCollisionQueryParams Query(SCENE_QUERY_STAT(DemolitionShock),false,User);
    TArray<FOverlapResult> Around;
    GetWorld()->OverlapMultiByChannel(Around,Point,FQuat::Identity,DemolitionTrace,FCollisionShape::MakeSphere(Radius),Query);
    struct FContact { ADestructibleAssetActor* Root; UPrimitiveComponent* Part; FVector Nearest; float Distance; };
    TArray<FContact> Contacts;
    for (const auto& O : Around)
    {
        auto* Root = Cast<ADestructibleAssetActor>(O.GetActor());
        auto* Part = O.GetComponent();
        if (!Root || !Part || Swing.Hit.Contains(Root->StableId)) continue;
        FVector Nearest;
        const float D = Part->GetClosestPointOnCollision(Point,Nearest);
        if (D < 0 || D > Radius) continue;
        if (D == 0) Nearest = Point;
        if (Tool.Tier==4 && Swing.bHeavy && FMath::Abs(Nearest.Z-Point.Z)>90) continue;
        FHitResult Obstacle;
        if (GetWorld()->LineTraceSingleByChannel(Obstacle,Point,Nearest,DemolitionTrace,Query) && Obstacle.GetActor()!=Root) continue;
        Contacts.Add({Root,Part,Nearest,D});
    }
    Contacts.Sort([](const FContact& A, const FContact& B)
    {
        return A.Distance == B.Distance ? A.Root->StableId.LexicalLess(B.Root->StableId) : A.Distance < B.Distance;
    });
    for (const auto& C : Contacts)
    {
        if (Swing.Hit.Num() >= Tool.MaxTargets) break;
        if (Swing.Hit.Contains(C.Root->StableId)) continue;
        Swing.Hit.Add(C.Root->StableId);
        const float Strength = (1.f - .70f*C.Distance/Radius)*(Swing.bHeavy ? Tool.HeavyMultiplier : 1.f);
        const int32 Before=Economy->Progress(C.Root->StableId).DamageBP;
        if (C.Root->Impact(Tool.Tier,FMath::RoundToInt(Tool.BaseDamage*Strength),C.Nearest,
            (C.Nearest-Point).GetSafeNormal(UE_SMALL_NUMBER,FVector::UpVector),Tool.ImpulseKgCmPerS/Tool.MaxTargets,C.Part)) Confirm(C.Root,Swing,Before);
    }
}

UStaticMeshComponent* UDemolitionWorldSubsystem::Shape(AActor* Actor, USceneComponent* Parent, FName Form,
    FVector Location, FVector Scale, FLinearColor Color, bool bSolid)
{
    auto* Mesh = NewObject<UStaticMeshComponent>(Actor);
    Mesh->SetMobility(EComponentMobility::Movable);
    if (Parent) Mesh->SetupAttachment(Parent);
    else if (!Actor->GetRootComponent()) Actor->SetRootComponent(Mesh);
    const FString Path = FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"),*Form.ToString(),*Form.ToString());
    Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));
    Mesh->SetCollisionEnabled(bSolid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    Mesh->SetCollisionObjectType(ECC_WorldStatic);
    Mesh->SetCollisionResponseToChannel(DemolitionTrace,ECR_Ignore);
    Mesh->SetRelativeLocation(Location);
    Mesh->SetRelativeScale3D(Scale);
    Mesh->RegisterComponent();
    static TWeakObjectPtr<UMaterialInterface> ShapeMaterial;
    if (!ShapeMaterial.IsValid() && FPackageName::DoesPackageExist(TEXT("/Game/Demolition/Phase3/Surface/M_Opaque")))
        ShapeMaterial = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Demolition/Phase3/Surface/M_Opaque.M_Opaque"));
    if (ShapeMaterial.IsValid()) Mesh->SetMaterial(0,ShapeMaterial.Get());
    if (auto* MID = Mesh->CreateDynamicMaterialInstance(0)) MID->SetVectorParameterValue(TEXT("Color"),Color);
    return Mesh;
}

void UDemolitionWorldSubsystem::QueueSupport(ADestructibleAssetActor* Parent)
{
    auto* Account=Economy->Account.Get();
    const FVector Center=Parent->IntactMesh->Bounds.Origin;
    TArray<ADestructibleAssetActor*> Ordered;
    for (ADestructibleAssetActor* Child : Parent->SupportedDependents)
    {
        if (!IsValid(Child) || Child==Parent || Child->GetWorld()!=GetWorld() ||
            Economy->Progress(Child->StableId).DamageBP==10000) continue;
        Ordered.AddUnique(Child);
    }
    Ordered.Sort([Center](const ADestructibleAssetActor& A,const ADestructibleAssetActor& B)
    {
        const double DA=FVector::DistSquared(Center,A.IntactMesh->Bounds.Origin);
        const double DB=FVector::DistSquared(Center,B.IntactMesh->Bounds.Origin);
        return DA==DB ? A.StableId.LexicalLess(B.StableId) : DA<DB;
    });
    // Each child can enqueue its own next tier only after committing. Stagger wide fans, too.
    double Delay=0;
    for (int32 I=0; I<Ordered.Num(); ++I)
    {
        auto* Child=Ordered[I];
        if (I%MaxRoots==0)
            Delay+=.05+.07*FMath::Min(1.,FVector::Dist(Center,Child->IntactMesh->Bounds.Origin)/2600.);
        auto& Task=Account->Supports.AddDefaulted_GetRef();
        Task.Target=Child->StableId;
        Task.Damage=Parent->CollapseDamage;
        Task.Map=Account->CurrentMap;
        Task.Remaining=Delay;
    }
}

void UDemolitionWorldSubsystem::AdvanceSupports(float Dt)
{
    if (!Economy || !Economy->Account) return;
    auto* S=Economy->Account.Get();
    TArray<FPendingSupport,TInlineAllocator<MaxRoots>> Due;
    for (int32 I=0; I<S->Supports.Num();)
    {
        auto& T=S->Supports[I];
        if (T.Map==S->CurrentMap && (T.Remaining-=Dt)<=0 && Due.Num()<MaxRoots)
        {
            Due.Add(T);
            S->Supports.RemoveAt(I,1,EAllowShrinking::No);
        }
        else ++I;
    }
    if (Due.Num()) { ++WaveTicks; ++S->CommitSeq; PeakRoots=FMath::Max(PeakRoots,Due.Num()); }
    for (const auto& T : Due)
        if (auto* Root=Roots.FindRef(T.Target).Get())
            Root->ApplyHit(T.Damage,Root->IntactMesh->Bounds.Origin,FVector::DownVector,14000,nullptr,true);
}

void UDemolitionWorldSubsystem::BeginBudget()
{
    if (LaunchFrame!=GFrameCounter) { LaunchFrame=GFrameCounter; Launched=0; }
}

void UDemolitionWorldSubsystem::RecordSupportLoss(int64 Delta, bool bBroken)
{
    const double Now = GetWorld()->GetTimeSeconds();
    if (Now >= ChainEnd) { ChainGold = 0; ChainBreaks = 0; }
    ChainEnd = Now + 2.8;
    StructuralGold += Delta;
    ChainGold += Delta;
    if (bBroken) { ++StructuralBreaks; ++ChainBreaks; }
}

int32 UDemolitionWorldSubsystem::AwakeDebris() const
{
    int32 Count = 0;
    for (const auto& Body : Bodies)
        if (auto* C = Body.Part.Get(); C && C->IsSimulatingPhysics() && C->IsAnyRigidBodyAwake()) ++Count;
    return Count;
}

void UDemolitionWorldSubsystem::Launch(UStaticMeshComponent* Part, FVector Direction, float Impulse)
{
    BeginBudget();
    if (Bodies.Num() >= MaxBodies || Launched >= MaxLaunches || Impulse <= 0)
    {
        // A large support chain can release hundreds of pieces in the same tick.
        // Defer excess launches instead of leaving whole roof spans in mid-air.
        if (Impulse > 0) PendingBodies.Add({Part,Direction,Impulse});
        Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        return;
    }
    ++Launched;
    PeakLaunches=FMath::Max(PeakLaunches,Launched);
    Part->SetSimulatePhysics(true);
    if (!Part->IsSimulatingPhysics()) return;
    Part->SetUseCCD(Part->Bounds.BoxExtent.GetMin()<9);
    Part->SetLinearDamping(.55f);
    Part->SetAngularDamping(.95f);
    const float Mass = FMath::Max(.01f,Part->GetMass());
    const FVector Dir = (Direction+FVector::UpVector*.46+FMath::VRand()*.36).GetSafeNormal();
    Part->AddImpulse(Dir*FMath::Min(Impulse,Mass*1200));
    Part->SetPhysicsAngularVelocityInDegrees(FMath::VRand()*220);
    Bodies.Add({Part, GetWorld()->GetTimeSeconds(),0});
}

void UDemolitionWorldSubsystem::PrimeEffects()
{
    if (Shards.Num()) return;
    for (const TCHAR* Key : {TEXT("Glass"),TEXT("Wood"),TEXT("Rock"),TEXT("Tile"),TEXT("Foil")})
        Shards.Add(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Demolition/Equipment/SM_Shard_%s.SM_Shard_%s"),Key,Key)));
    Plane=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane"));
    Crystal=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Demolition/Landmarks/Materials/MI_CR.MI_CR"));
    Dust=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Demolition/Equipment/M_Dust.M_Dust"));
}

void UDemolitionWorldSubsystem::Burst(const FAssetSpec& Spec,FVector Where,FVector Normal,bool bFine)
{
    if (!FApp::CanEverRender() || IsRunningCommandlet() || !GetWorld()->HasBegunPlay()) return;
    PrimeEffects();
    if (!IsValid(EffectHost))
    {
        FActorSpawnParameters Params;
        Params.ObjectFlags |= RF_Transient;
        EffectHost=GetWorld()->SpawnActor<AActor>(Params);
        auto* Origin=NewObject<USceneComponent>(EffectHost);
        EffectHost->SetRootComponent(Origin);
        Origin->RegisterComponent();
    }
    const bool Gold=Spec.MaterialSlots.Contains("GOLD");
    const int32 Type=Spec.Profile=="G" ? 0 : Spec.Profile=="W" ? 1 : Spec.Profile=="C" ? 3 : Spec.Profile=="M" ? 4 : 2;
    const float Scale=Spec.MinTier==4 ? 3.65f : Spec.MinTier==3 ? 1.54f : 1.f;
    const int32 N=bFine ? (Type==0 ? 38 : 22) : 12, Puffs=bFine ? 12 : 7;
    FVector X,Y;
    Normal=Normal.GetSafeNormal(UE_SMALL_NUMBER,FVector::UpVector);
    Normal.FindBestAxisVectors(X,Y);
    for (int32 I=0; I<N+Puffs && Chips.Num()<220; ++I)
    {
        const bool Smoke=I<Puffs;
        auto& Pool=Smoke ? SpareDust : SpareChips;
        UStaticMeshComponent* C=nullptr;
        if (Pool.Num()) C=Pool.Pop(EAllowShrinking::No);
        else
        {
            C=NewObject<UStaticMeshComponent>(EffectHost);
            C->SetMobility(EComponentMobility::Movable);
            C->SetupAttachment(EffectHost->GetRootComponent());
            C->SetCanEverAffectNavigation(false);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetCastShadow(false);
            if (Smoke)
            {
                C->SetStaticMesh(Plane);
                C->SetMaterial(0,Dust);
                C->CreateDynamicMaterialInstance(0);
            }
            C->RegisterComponent();
        }
        C->SetVisibility(true);
        const float Angle=2*PI*I/Puffs+FMath::FRandRange(-.1f,.1f);
        const FVector Radial=X*FMath::Cos(Angle)+Y*FMath::Sin(Angle);
        const float Size=Scale*(Smoke ? FMath::FRandRange(.36f,.58f) : FMath::FRandRange(.4f,bFine ? 1.25f : .75f));
        const float Life=Smoke ? FMath::FRandRange(.34f,.56f) : FMath::FRandRange(.27f,.74f);
        FVector V;
        if (Smoke)
        {
            if (auto* MID=Cast<UMaterialInstanceDynamic>(C->GetMaterial(0)))
            {
                MID->SetVectorParameterValue("Tint",FMath::Lerp(Spec.Tint(),FLinearColor(.73f,.69f,.59f),.59f));
                MID->SetScalarParameterValue("Density",.45f);
            }
            V=(Radial*FMath::FRandRange(106.f,160.f)+Normal*29+FVector::UpVector*22)*Scale;
        }
        else
        {
            C->SetStaticMesh(Shards[Gold && I%3==0 ? 4 : Type]);
            if (Type==0) C->SetMaterial(0,Crystal);
            else C->EmptyOverrideMaterials();
            V=(Normal*.56+FMath::VRand()+FVector::UpVector*.49)*FMath::FRandRange(178.f,329.f)*FMath::Sqrt(Scale);
        }
        C->SetWorldTransform(FTransform(FMath::VRand().Rotation(),Where+(Normal*3+Radial*4)*Scale,FVector(Size)));
        Chips.Add({C,V,Life,Life,Size,Smoke});
    }
}

void UDemolitionWorldSubsystem::Recall(FVector Center)
{
    PendingBodies.Reset();
    int32 Index = 0;
    if (!Economy) return;
    // Keep the most recently struck pieces within reach, even late in a contract.
    TArray<FName> Ids;
    Roots.GetKeys(Ids);
    Ids.Sort([this](const FName& A, const FName& B)
    {
        return Economy->Progress(A).Revision > Economy->Progress(B).Revision;
    });
    const auto* Player = GetWorld()->GetFirstPlayerController();
    const FRotator Facing(0,Player ? Player->GetControlRotation().Yaw : 0.,0);
    for (const FName Id : Ids)
    {
        auto* Root = Roots.FindRef(Id).Get();
        if (!Root) continue;
        const auto& Stages = Economy->Progress(Id).ZoneStage;
        for (int32 I = 0; I < Root->Chunks.Num(); ++I)
            if (Stages.IsValidIndex(I) && Stages[I] == 1)
            {
                const int32 Col = Index%7;
                const int32 Side = ((Col+1)/2) * (Col%2 == 1 ? 1 : -1);
                Root->Recover(Root->Chunks[I], Center+Facing.RotateVector(FVector(100*(Index/7),100*Side,0)));
                ++Index;
            }
    }
    Message(FString::Printf(TEXT("已集中 %d 块可追打残骸"),Index));
}

void UDemolitionWorldSubsystem::Tick(float Dt)
{
    const double Now = GetWorld()->GetTimeSeconds();
    BeginBudget();
    AdvanceSupports(Dt);
    while (PendingBodies.Num() && Launched < MaxLaunches && Bodies.Num() < MaxBodies)
    {
        const FPendingBody B=PendingBodies[0];
        PendingBodies.RemoveAt(0,1,EAllowShrinking::No);
        if (auto* C = B.Part.Get(); C && C->IsVisible() && !C->IsSimulatingPhysics())
        {
            C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
            Launch(C,B.Direction,B.Impulse);
        }
    }
    if (Now >= ComboEnd) { Combo = 0; ComboGold = 0; }
    Popups.RemoveAll([Now](const auto& P){return Now-P.Start > 1.05;});
    for (int32 I = Chips.Num()-1; I >= 0; --I)
    {
        auto& C = Chips[I];
        auto* M = C.Mesh.Get();
        C.Life -= Dt;
        if (M && C.Life > 0)
        {
            const float Alpha=1-C.Life/C.Duration;
            if (C.Dust)
            {
                C.Velocity*=FMath::Exp(-3.3f*Dt);
                M->SetWorldScale3D(FVector(C.Size*(.56f+Alpha*1.85f)));
                if (auto* PC=GetWorld()->GetFirstPlayerController())
                    M->SetWorldRotation(FRotationMatrix::MakeFromZ(-PC->GetControlRotation().Vector()).Rotator());
                if (auto* MID=Cast<UMaterialInstanceDynamic>(M->GetMaterial(0)))
                    MID->SetScalarParameterValue("Density",.66f*FMath::Square(1-Alpha));
            }
            else
            {
                C.Velocity.Z-=924*Dt;
                M->AddLocalRotation(FRotator(470,230,180)*Dt);
                if (Alpha>.76f) M->SetWorldScale3D(FVector(C.Size*(1-Alpha)/.24f));
            }
            M->AddWorldOffset(C.Velocity*Dt);
            continue;
        }
        if (M)
        {
            M->SetVisibility(false);
            (C.Dust ? SpareDust : SpareChips).Add(M);
        }
        Chips.RemoveAtSwap(I);
    }
    for (int32 I = Bodies.Num()-1; I >= 0; --I)
    {
        auto& B = Bodies[I];
        auto* Part = B.Part.Get();
        if (Part && Part->IsSimulatingPhysics())
        {
            const FVector V = Part->GetPhysicsLinearVelocity();
            if (V.SizeSquared() > 1440000.) Part->SetPhysicsLinearVelocity(V.GetClampedToMaxSize(1200));
            B.Still = V.SizeSquared() < 16 ? B.Still+Dt : 0;
            auto* Root = Cast<ADestructibleAssetActor>(Part->GetOwner());
            const FVector Origin = Root->GetActorLocation();
            if (Part->Bounds.Origin.Z < Origin.Z-1500 || FVector::DistSquared2D(Part->Bounds.Origin,Origin) > 4500.*4500.)
                Root->Recover(Part,Origin);
            else if (B.Still < .38 && Now-B.Since < (PendingBodies.IsEmpty() ? 5. : 1.75)) continue;
            else
            {
                Part->SetNotifyRigidBodyCollision(false);
                Part->PutRigidBodyToSleep();
                Part->SetSimulatePhysics(false);
                Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            }
        }
        Bodies.RemoveAtSwap(I);
    }
}
