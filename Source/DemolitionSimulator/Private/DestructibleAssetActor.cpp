#include "DestructibleAssetActor.h"
#include "DemolitionEconomy.h"
#include "DemolitionWorldSubsystem.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "GeometryCollection/GeometryCollectionObject.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "DemolitionAudioSubsystem.h"

ADestructibleAssetActor::ADestructibleAssetActor()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.bStartWithTickEnabled = false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Origin")));
    IntactMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Intact"));
    IntactMesh->SetupAttachment(RootComponent);
    IntactMesh->SetCollisionProfileName(TEXT("DemolitionRoot"));
    IntactMesh->SetCollisionResponseToChannel(DemolitionTrace,ECR_Block);
}

void ADestructibleAssetActor::Configure(FName Id, const FAssetSpec& Data, UStaticMesh* Mesh, bool bProxy)
{
    StableId = Id;
    Spec = Data;
    Spec.IntactMesh = Mesh;
    bTrainingProxy = bProxy;
    IntactMesh->SetStaticMesh(Mesh);
}

void ADestructibleAssetActor::BeginPlay()
{
    Super::BeginPlay();
    auto* World = GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>();
    if (!World || !World->RegisterRoot(this))
    {
        SetActorEnableCollision(false);
        SetActorHiddenInGame(true);
        return;
    }
    if (World->Economy) Restore();
}

UGeometryCollectionComponent* ADestructibleAssetActor::PrepareChaos()
{
    if (ChaosProxy) return ChaosProxy;
    if (auto* Collection = Spec.Collection.LoadSynchronous())
    {
        ChaosProxy = NewObject<UGeometryCollectionComponent>(this);
        ChaosProxy->SetupAttachment(RootComponent);
        ChaosProxy->SetVisibility(false);
        ChaosProxy->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        ChaosProxy->SetSimulatePhysics(false);
        ChaosProxy->SetRestCollection(Collection);
        ChaosProxy->SetNotifyBreaks(true);
        ChaosProxy->SetNotifyCrumblings(true,true);
        ChaosProxy->RegisterComponent();
    }
    return ChaosProxy;
}

bool ADestructibleAssetActor::Restore()
{
    auto* World = GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>();
    if (!World || !World->Economy) return false;
    const auto& P = World->Economy->Progress(StableId);
    if (!P.TypeId.IsNone() && (P.TypeId != Spec.TypeId || P.Weights != Spec.ZoneWeights)) return false;
    if (bTrainingProxy && Surfaces.IsEmpty() && FPackageName::DoesPackageExist(TEXT("/Game/Demolition/Phase3/Surface/M_Opaque")))
        IntactMesh->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Demolition/Phase3/Surface/M_Opaque.M_Opaque")));
    if (Surfaces.IsEmpty())
        for (int32 I = 0; I < IntactMesh->GetNumMaterials(); ++I)
            if (auto* MID = IntactMesh->CreateDynamicMaterialInstance(I)) Surfaces.Add(MID);
    DamageFraction = P.DamageBP / 10000.f;
    if (P.DamageBP == 10000)
        for (AActor* Prop : SupportedScenery)
            if (IsValid(Prop)) { Prop->SetActorHiddenInGame(true); Prop->SetActorEnableCollision(false); }
    SetDamageLook(DamageFraction,0);
    if (P.DamageBP < 6500) return true;
    if (!Split()) return false;
    for (int32 I = 0; I < P.ZoneStage.Num(); ++I)
    {
        if (P.ZoneStage[I] == 2)
        {
            Chunks[I]->SetVisibility(false);
            Chunks[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        }
        else if (P.ZoneStage[I] == 1) Release(I,FVector::ZeroVector,0);
    }
    return true;
}

bool ADestructibleAssetActor::Split()
{
    if (Chunks.Num()) return true;
    const int32 N = Spec.ZoneWeights.Num();
    TArray<UStaticMesh*> Meshes;
    for (int32 I = 0; I < N; ++I)
    {
        UStaticMesh* Mesh = nullptr;
        if (bTrainingProxy) Mesh = IntactMesh->GetStaticMesh();
        else if (Spec.Parts.IsValidIndex(I)) Mesh = Spec.Parts[I].LoadSynchronous();
        if (!Mesh || !Mesh->GetBodySetup()) return false;
        Meshes.Add(Mesh);
    }
    IntactMesh->SetVisibility(false);
    IntactMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    float Height = -.5f;
    for (int32 I = 0; I < N; ++I)
    {
        auto* Part = NewObject<UStaticMeshComponent>(this);
        Part->SetupAttachment(RootComponent);
        Part->SetMobility(EComponentMobility::Movable);
        Part->SetStaticMesh(Meshes[I]);
        Part->SetCollisionProfileName(TEXT("DemolitionRoot"));
        Part->SetCollisionResponseToChannel(DemolitionTrace,ECR_Block);
        if (bTrainingProxy)
        {
            const float H = Spec.ZoneWeights[I] / 10000.f;
            Part->SetRelativeScale3D(FVector(1,1,H));
            Part->SetRelativeLocation(FVector(0,0,100*(Height+H*.5f)));
            Height += H;
        }
        else if (Spec.PartTransforms.IsValidIndex(I)) Part->SetRelativeTransform(Spec.PartTransforms[I]);
        Part->RegisterComponent();
        if (bTrainingProxy && Surfaces.Num()) Part->SetMaterial(0,Surfaces[0]);
        // Preserve the crack mask on the matching exterior surfaces after
        // segmentation. Newly exposed internal cuts retain their own material.
        if (!bTrainingProxy && IntactMesh->GetStaticMesh())
            for (int32 Slot=0; Slot<Part->GetNumMaterials(); ++Slot)
                for (int32 Source=0; Source<IntactMesh->GetNumMaterials(); ++Source)
                    if (Meshes[I]->GetMaterial(Slot)==IntactMesh->GetStaticMesh()->GetMaterial(Source))
                    {
                        Part->SetMaterial(Slot,IntactMesh->GetMaterial(Source));
                        break;
                    }
        Chunks.Add(Part);
    }
    return true;
}

void ADestructibleAssetActor::Release(int32 Zone, FVector Dir, float Impulse)
{
    auto* Part = Chunks[Zone].Get();
    Part->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
    Part->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
    Part->SetCollisionResponseToChannel(ECC_WorldDynamic,ECR_Ignore);
    Part->SetCollisionResponseToChannel(ECC_Visibility,ECR_Ignore);
    if (Impulse>0)
    {
        Part->OnComponentHit.AddUniqueDynamic(this,&ThisClass::OnDebrisHit);
        Part->SetNotifyRigidBodyCollision(true);
    }
    GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>()->Launch(Part,Dir,Impulse);
}

void ADestructibleAssetActor::OnDebrisHit(UPrimitiveComponent* Chunk,AActor* Other,UPrimitiveComponent* Surface,
    FVector NormalImpulse,const FHitResult& Hit)
{
    const double Now=GetWorld()->GetTimeSeconds();
    if (!Chunk || !Surface || Other==this || Now<NextBounce || !Chunk->IsSimulatingPhysics()) return;
    // Impulse/mass captures the incoming normal speed even after Chaos resolved contact.
    const double Speed=NormalImpulse.Size()/FMath::Max(.1f,Chunk->GetMass());
    if (Speed<92) return;
    NextBounce=Now+.145;
    const FName Set=Spec.Profile=="G" || Spec.Profile=="C" ? "Debris_G" : Spec.Profile=="M" ? "Debris_M" : "Debris_W";
    GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("Debris",Set,Hit.ImpactPoint);
}

int32 ADestructibleAssetActor::ClosestZone(FVector Point, UPrimitiveComponent* Contact, const TArray<uint8>& Stages, uint8 Stage) const
{
    double Best = DBL_MAX;
    int32 Selected = INDEX_NONE;
    for (int32 I = 0; I < Chunks.Num(); ++I)
    {
        if (Stages[I] != Stage) continue;
        if (Chunks[I] == Contact) return I;
        const double D = Chunks[I]->Bounds.GetBox().ComputeSquaredDistanceToPoint(Point);
        if (D < Best) { Best = D; Selected = I; }
    }
    return Selected;
}

void ADestructibleAssetActor::SetDamageLook(float Fraction, float Flash)
{
    for (UMaterialInstanceDynamic* Surface : Surfaces)
    {
        Surface->SetScalarParameterValue(TEXT("Damage"),Fraction >= .30f ? Fraction : 0.f);
        Surface->SetScalarParameterValue(TEXT("HitFlash"),Flash);
        if (bTrainingProxy)
        {
            const FLinearColor Base = Spec.Tint() * (Fraction >= .30f ? .58f : 1.f);
            Surface->SetVectorParameterValue(TEXT("Color"),FMath::Lerp(Base,FLinearColor::White,Flash));
        }
    }
}

void ADestructibleAssetActor::Tick(float Dt)
{
    Super::Tick(Dt);
    Pulse = FMath::Max(0.f,Pulse-Dt);
    const float Alpha = Pulse/.14f;
    IntactMesh->SetRelativeLocation(FVector(0,Alpha*FMath::Sin(Pulse*115)*1.5,0));
    SetDamageLook(DamageFraction,Alpha);
    if (Pulse <= 0) SetActorTickEnabled(false);
}

bool ADestructibleAssetActor::Impact(int32 Tier, int32 Damage, FVector Point, FVector Direction, float Impulse, UPrimitiveComponent* Contact)
{
    auto* World = GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>();
    if (!World || !World->Economy || !World->Economy->Account || !World->Economy->Account->Owns(Tier)) return false;
    if (!Penetrates(Tier,Spec))
    {
        GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("Reject","Reject",Point);
        World->Message(FString::Printf(TEXT("受阻   需要【%s】"),*UDemolitionCatalog::Tool(Spec.MinTier).Label));
        World->Burst(Spec,Point,-Direction,false);
        return false;
    }
    return ApplyHit(Damage,Point,Direction,Impulse,Contact,false);
}

bool ADestructibleAssetActor::ApplyHit(int32 Damage, FVector Point, FVector Direction, float Impulse, UPrimitiveComponent* Contact, bool bStructural)
{
    auto* World = GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>();
    if (!World || !World->Economy || Damage <= 0 || World->Roots.FindRef(StableId).Get() != this) return false;
    auto* Bank = World->Economy.Get();
    const FRootProgress Old = Bank->Progress(StableId);
    if (Old.FractureBP == 10000 || (bStructural && Old.DamageBP == 10000)) return false;
    if (!Old.TypeId.IsNone() && (Spec.ZoneWeights != Old.Weights || Spec.TypeId != Old.TypeId)) return false;
    const int32 Lost = Old.LostHP + FMath::Min(Spec.MaxHP-Old.LostHP,Damage);
    TArray<uint8> Stages = Old.ZoneStage;
    if (Stages.IsEmpty()) Stages.Init(0,Spec.ZoneWeights.Num());
    const bool bFinal = Lost == Spec.MaxHP;
    const bool bFine = Old.LostHP == Spec.MaxHP;
    if (10000LL * Lost >= 6500LL * Spec.MaxHP)
    {
        if (!Split())
        {
            World->Message(TEXT("分区网格缺失，已保留原进度"));
            return false;
        }
        if (bFine)
        {
            const int32 Z = ClosestZone(Point,Contact,Stages,1);
            if (Z == INDEX_NONE || (Contact && Chunks[Z] != Contact)) return false;
            auto* Part = Chunks[Z].Get();
            Part->SetSimulatePhysics(false);
            Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Part->SetVisibility(false);
            Stages[Z] = 2;
        }
        else if (bFinal)
        {
            const int32 N = FMath::Max(1,Stages.FilterByPredicate([](uint8 S){ return !S; }).Num());
            for (int32 I = 0; I < Stages.Num(); ++I)
                if (!Stages[I]) { Stages[I] = 1; Release(I,Direction,Impulse/N); }
        }
        else if (Old.DamageBP < 6500)
        {
            const int32 Z = ClosestZone(Point,Contact,Stages,0);
            if (Z != INDEX_NONE) { Stages[Z] = 1; Release(Z,Direction,Impulse); }
        }
    }
    DamageFraction = float(Lost)/Spec.MaxHP;
    Pulse = .14f;
    SetActorTickEnabled(true);
    SetDamageLook(DamageFraction,1);
    World->Burst(Spec,Point,-Direction,bFine || bFinal);
    auto* Audio=GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>();
    const FName Category=bFine ? "Crush" : bFinal ? "Break" : "Hit";
    Audio->Cue(Category,FName(*(Category.ToString()+TEXT("_")+Spec.Profile.ToString())),Point);
    if (bStructural && bFinal) Audio->Cue("Collapse","Collapse",Point);
    const int64 Delta = Bank->ApplyProgress(StableId,Spec,Lost,Stages);
    if (bStructural) World->RecordSupportLoss(Delta,bFinal);
    // Commit before traversing edges. A back edge sees a dead root and cannot cascade again.
    if (bFinal && !bFine)
    {
        for (AActor* Prop : SupportedScenery)
            if (IsValid(Prop)) { Prop->SetActorHiddenInGame(true); Prop->SetActorEnableCollision(false); }
        World->QueueSupport(this);
    }
    return true;
}

void ADestructibleAssetActor::Recover(UStaticMeshComponent* Part, FVector Center)
{
    if (!IsValid(Part) || !Part->IsVisible()) return;
    Part->SetSimulatePhysics(false);
    Part->SetWorldLocation(Center + FVector(0,0,Part->Bounds.BoxExtent.Z+2) - (Part->Bounds.Origin-Part->GetComponentLocation()),
                           false,nullptr,ETeleportType::TeleportPhysics);
    Part->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
}
