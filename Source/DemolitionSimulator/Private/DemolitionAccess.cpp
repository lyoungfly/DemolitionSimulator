#include "DemolitionPlayerController.h"
#include "DemolitionGameMode.h"
#include "DemolitionAudioSubsystem.h"
#include "DemolitionCharacter.h"
#include "DemolitionEconomy.h"
#include "DemolitionExcavatorPawn.h"
#include "DestructibleAssetActor.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
    // Four telescopic legs reach the actual paving at each corner. Keep them
    // cosmetic so on-demand platforms cannot block a passage or a bucket trace.
    void FitDeckLegs(AStaticMeshActor* Lift, FVector Base, FRotator Heading, bool Vehicle)
    {
        auto* Deck = Lift->GetStaticMeshComponent();
        TInlineComponentArray<UStaticMeshComponent*> Old(Lift);
        for (auto* C : Old) if (C!=Deck && C->ComponentHasTag("LiftLeg")) C->DestroyComponent();
        FCollisionQueryParams Query(SCENE_QUERY_STAT(DeckLegs),false,Lift);
        // Leave the signed-off collision, placement and reach checks in place.
        auto* Top=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Demolition/Landmarks/UpgradeB/SM_LiftBed.SM_LiftBed"));
        auto* Tower=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Demolition/Landmarks/UpgradeB/SM_LiftTower.SM_LiftTower"));
        Deck->SetVisibility(!Top || !Tower);
        if (!Top || !Tower) return;
        auto Section=[&](UStaticMesh* Mesh,double Z,double Height)
        {
            auto* C=NewObject<UStaticMeshComponent>(Lift);
            C->ComponentTags.Add("LiftLeg");
            C->SetMobility(EComponentMobility::Movable);
            C->SetStaticMesh(Mesh);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            C->SetupAttachment(Deck);
            C->SetRelativeLocation(FVector(0,0,Z));
            C->SetRelativeScale3D(FVector(1,1,Height));
            C->RegisterComponent();
        };
        Section(Top,0,1);
        const FVector S=Deck->GetComponentScale();
        const FVector Origin=Deck->GetComponentLocation();
        double Lowest=Origin.Z;
        for (double X : {-2.024,2.024}) for (double Y : {-2.03,2.03})
        {
            const FVector At=Deck->GetComponentTransform().TransformPosition(FVector(X*100,Y*100,-21));
            FHitResult Hit;
            const bool Found=Lift->GetWorld()->LineTraceSingleByObjectType(Hit,At,At-FVector(0,0,7500),
                    FCollisionObjectQueryParams(ECC_WorldStatic),Query);
            Lowest=FMath::Min(Lowest,Found ? Hit.ImpactPoint.Z : 0.);
        }
        const double Span=(Origin.Z-Lowest)/S.Z-23;
        const int32 Stages=FMath::Clamp(FMath::RoundToInt(Span/260.),1,24);
        if (Span>4) for (int32 K=0; K<Stages; ++K)
            Section(Tower,-23-K*Span/Stages,Span/(Stages*250.));
        UE_LOG(LogTemp,Display,TEXT("DSB_LIFT %s z=%.2f ground=%.2f stages=%d heavy=%d yaw=%.1f at=%.2f"),
            *Lift->GetName(),Origin.Z,Lowest,Stages,Vehicle,Heading.Yaw,Base.Z);
    }
}

void ADemolitionPlayerController::UpdateDecks(bool bRequestHigh)
{
    auto Occupied = [&](AStaticMeshActor* Platform)
    {
        const auto Box = Platform->GetStaticMeshComponent()->Bounds.GetBox();
        auto Near = [&](const AActor* A)
        {
            if (!IsValid(A)) return false;
            const auto P = A->GetActorLocation();
            return P.Z >= Box.Max.Z-10 && P.Z < Box.Max.Z+440 &&
                Box.ExpandBy(FVector(90,90,440)).IsInside(P);
        };
        return (!Driving() && Near(Worker)) || Near(Machine);
    };
    auto SetActive = [](AStaticMeshActor* Platform,bool Active)
    {
        if (Platform->IsHidden()==Active) Platform->SetActorHiddenInGame(!Active);
        if (Platform->GetActorEnableCollision()!=Active) Platform->SetActorEnableCollision(Active);
    };
    if (HighDeck)
    {
        if (bRequestHigh && HighDeck->IsHidden())
            FitDeckLegs(HighDeck,HighDeck->GetActorLocation(),HighDeck->GetActorRotation(),true);
        SetActive(HighDeck,bRequestHigh || (!HighDeck->IsHidden() && Occupied(HighDeck)));
    }
    if (Lift && !Lift->IsHidden() && !Occupied(Lift)) SetActive(Lift,false);
}

void ADemolitionPlayerController::CheckPassages()
{
    const double Now = GetWorld()->GetTimeSeconds();
    if (!Worker || Now < NextPassage) return;
    ADemolitionPassage* Nearest = nullptr;
    double Distance = 1750.;
    for (TActorIterator<ADemolitionPassage> It(GetWorld()); It; ++It)
    {
        const FVector Delta = It->GetActorLocation()-Worker->GetActorLocation();
        const double D = Delta.Size2D();
        if (D >= Distance || FMath::Abs(Delta.Z+92) > 220) continue;
        if (D > It->Radius && (GetControlRotation().Vector() | Delta.GetSafeNormal2D()) < .55) continue;
        Nearest = *It;
        Distance = D;
    }
    if (!Nearest) return;
    if (Distance > Nearest->Radius)
    {
        if (Now >= Site->NoticeEnd && !Site->Combo)
            Site->Message(FString::Printf(TEXT("前往 %s    ·    %.1f m"),*Nearest->PlaceName,Distance*.01),.25f);
        return;
    }
    FVector Ground;
    if (!CanStand(Nearest->Destination.GetLocation(),Ground,false)) return;
    NextPassage = Now+1.15;
    Worker->CancelAction();
    Worker->GetCharacterMovement()->StopMovementImmediately();
    Worker->SetActorLocation(Ground,false,nullptr,ETeleportType::TeleportPhysics);
    SetControlRotation(Nearest->Destination.Rotator());
    SafeWorker = Ground;
    Save->State->SpawnPad = Nearest->AreaIndex;
    ++Save->State->CommitSeq;
    Site->Message(TEXT("已到达  ")+Nearest->PlaceName);
}

// This only positions the operator. Damage still comes from the ordinary input,
// tool timing, shape sweeps, penetration test and persistent StableId ledger.
bool ADemolitionPlayerController::TravelToTarget()
{
    if (!Worker || !GetPawn() || !Site || Save->bPreview) return false;
    const bool Vehicle = Driving();
    TArray<ADestructibleAssetActor*> Available;
    for (const auto& Pair : Site->Roots)
    {
        auto* R = Pair.Value.Get();
        if (!R || !R->bHasAccess || !Save->State->Owns(R->Spec.MinTier) || (R->Spec.MinTier==4)!=Vehicle ||
            Bank->Progress(R->StableId).DamageBP == 10000) continue;
        bool Blocked = false;
        for (ADestructibleAssetActor* B : R->AccessBlockers)
            if (IsValid(B) && Bank->Progress(B->StableId).DamageBP < 10000) { Blocked = true; break; }
        if (!Blocked) Available.Add(R);
    }
    Available.Sort([](const ADestructibleAssetActor& A,const ADestructibleAssetActor& B)
    {
        if (A.Spec.MinTier != B.Spec.MinTier) return A.Spec.MinTier < B.Spec.MinTier;
        return A.StableId.LexicalLess(B.StableId);
    });
    const int32 Last = Available.IndexOfByKey(LastTarget.Get());
    const int32 Focused = Available.IndexOfByKey(Focus.Get());
    const int32 First = Focused >= 0 && Focused != Last ? Focused : Last+1;
    FCollisionQueryParams Params(SCENE_QUERY_STAT(DemolitionLift),false,GetPawn());
    if (Lift) Params.AddIgnoredActor(Lift);
    for (int32 I=0; I<Available.Num(); ++I)
    {
        auto* R = Available[(First+I)%Available.Num()];
        const FTransform& Place = R->WorkPosition;
        const FVector Base = Place.GetLocation();
        const FRotator Facing(0,Place.Rotator().Yaw,0);
        const FVector At = Base + FVector(0,0,Vehicle ? 56. : 93.);
        const auto Shape = Vehicle ? FCollisionShape::MakeBox(ADemolitionExcavatorPawn::Extents()) :
                                     FCollisionShape::MakeCapsule(36,90);
        if (GetWorld()->OverlapBlockingTestByChannel(At,Facing.Quaternion(),ECC_Pawn,Shape,Params)) continue;
        if (R->bNeedsDeck)
        {
            UStaticMesh* Mesh = R->WorkDeck.LoadSynchronous();
            if (!Mesh) continue;
            if (!Lift)
            {
                Lift = GetWorld()->SpawnActor<AStaticMeshActor>();
                if (!Lift) continue;
                Lift->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
            }
            auto* Deck = Lift->GetStaticMeshComponent();
            Deck->SetStaticMesh(Mesh);
            Deck->SetCollisionResponseToChannel(DemolitionTrace,ECR_Ignore);
            const FVector Scale = Vehicle ? FVector(1.02,1.04,1) : FVector(.21,.21,.38);
            // Detach before moving a platform underneath a standing character.
            // Otherwise based movement can apply the whole trip a second time.
            if (Worker->GetMovementBaseObject()==Deck)
                Worker->SetBase(static_cast<FMovementBaseInterfaceData*>(nullptr));
            Lift->SetActorTransform(FTransform(Facing+FRotator(0,90,0),Base-FVector(0,0,.7),Scale),
                                    false,nullptr,ETeleportType::TeleportPhysics);
            Lift->SetActorEnableCollision(true);
            Lift->SetActorHiddenInGame(false);
            FitDeckLegs(Lift,Base,Facing,Vehicle);
        }
        else if (Lift) { Lift->SetActorEnableCollision(false); Lift->SetActorHiddenInGame(true); }
        if (Vehicle)
        {
            Machine->ResetPose();
            Machine->SetActorLocationAndRotation(At,Facing,false,nullptr,ETeleportType::TeleportPhysics);
            SetControlRotation(FRotator(-16,Facing.Yaw,0));
        }
        else
        {
            Worker->CancelAction();
            Worker->GetCharacterMovement()->StopMovementImmediately();
            Worker->SetActorLocationAndRotation(At,Facing,false,nullptr,ETeleportType::TeleportPhysics);
            bWorkCrouch = R->bCrouchAccess;
            if (bWorkCrouch) Worker->Crouch();
            else Worker->UnCrouch();
            if (Bank->Select(R->Spec.MinTier)) Worker->SetTool(R->Spec.MinTier);
            SetControlRotation(Place.Rotator());
        }
        LastTarget = R;
        // Stream the selected span while the player lines up a shot. The handle
        // only pins this work site's assets and is released on retarget/travel.
        TArray<ADestructibleAssetActor*> Pending = {R};
        TSet<ADestructibleAssetActor*> Seen;
        TSet<FSoftObjectPath> Paths;
        while (Pending.Num())
        {
            auto* Next = Pending.Pop(EAllowShrinking::No);
            if (!IsValid(Next) || Seen.Contains(Next) || Bank->Progress(Next->StableId).DamageBP==10000) continue;
            Seen.Add(Next);
            for (const auto& Part : Next->Spec.Parts)
                if (!Part.IsNull()) Paths.Add(Part.ToSoftObjectPath());
            for (ADestructibleAssetActor* Child : Next->SupportedDependents) Pending.Add(Child);
        }
        WorkParts = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths.Array());
        NextPassage = GetWorld()->GetTimeSeconds()+2;
        SafeWorker = At;
        GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("UI","UI_Travel");
        Site->Message(R->Spec.Label + (Vehicle ? TEXT("    /    右键破拆") : TEXT("    /    左键破拆")));
        return true;
    }
    Site->Message(Vehicle ? TEXT("暂无可定位的重型目标，请下车查看其他构件") : TEXT("暂无可定位的手持目标，请升级装备或驾驶挖掘机"));
    return false;
}

