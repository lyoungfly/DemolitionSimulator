#if WITH_DEV_AUTOMATION_TESTS
#include "DemolitionPlayerController.h"
#include "DemolitionCharacter.h"
#include "DemolitionExcavatorPawn.h"
#include "DemolitionEconomy.h"
#include "DemolitionWorldSubsystem.h"
#include "DestructibleAssetActor.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "InputKeyEventArgs.h"

// Dedicated standalone smoke run. All state lives in a new GUID-named practice slot.
// All test income comes from legal hits on registered roots, including the fine stages.
namespace DemolitionPlaytest
{
    static int32 Step;
    static int64 BeforeTravel;
    static int64 BeforeScoop;
    static bool bFailed;
    static FName FirstId("BM.Practice.BM_16.0001");

    static bool Expect(bool Pass,const TCHAR* What)
    {
        if (Pass) { UE_LOG(LogTemp,Display,TEXT("DS_CHECK %s"),What); }
        else
        {
            bFailed = true;
            UE_LOG(LogTemp,Error,TEXT("DS_SMOKE_FAIL step=%d %s"),Step,What);
            FPlatformMisc::RequestExitWithStatus(true,1);
        }
        return Pass;
    }

    static void Photo(const TCHAR* Name)
    {
        if (!FParse::Param(FCommandLine::Get(),TEXT("DemolitionShots"))) return;
        const FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Phase3")/Name);
        FScreenshotRequest::RequestScreenshot(Path,true,false,false,FIntRect(),true);
    }

    static void Press(ADemolitionPlayerController* PC,const FKey& Key)
    {
        auto Send = [PC,Key](EInputEvent Event)
        {
            PC->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),Key,Event,FPlatformTime::Cycles64()));
        };
        Send(IE_Pressed);
        FTimerHandle Hold;
        PC->GetWorldTimerManager().SetTimer(Hold,FTimerDelegate::CreateWeakLambda(PC,[Send](){ Send(IE_Released); }),.09f,false);
    }

    static void ClearRoot(ADestructibleAssetActor* A,UDemolitionEconomyComponent* E,int32 Tier)
    {
        const auto& Tool = UDemolitionCatalog::Tool(Tier);
        for (int32 N = 0; N < 120 && E->Progress(A->StableId).DamageBP < 10000; ++N)
            if (!A->Impact(Tier,Tool.BaseDamage,A->GetActorLocation(),FVector::ForwardVector,0)) break;
        for (UStaticMeshComponent* Part : A->Chunks)
            if (Part->IsVisible()) A->Impact(Tier,Tool.BaseDamage,Part->Bounds.Origin,FVector::ForwardVector,0,Part);
    }

    static void Advance(UWorld* W)
    {
        if (bFailed) return;
        auto* PC = Cast<ADemolitionPlayerController>(W->GetFirstPlayerController());
        if (!Expect(PC && PC->Bank && PC->Save->bPreview && PC->Worker && PC->GetPawn(),TEXT("practice controller owns a pawn"))) return;
        auto* Site = PC->Site.Get();
        auto* Bank = PC->Bank.Get();
        auto* Account = Bank->Account.Get();
        switch (Step++)
        {
        case 0:
            if (!Expect(Account->WalletGold == 0 && Site->Roots.Num() >= 72 && Site->ContractValue > 0,TEXT("fresh account and registered practice roots"))) return;
            PC->RefreshTarget();
            if (auto* Initial = Site->Roots.FindRef(FirstId).Get())
            {
                FVector Eye;
                FRotator View;
                PC->GetPlayerViewPoint(Eye,View);
                UE_LOG(LogTemp,Display,TEXT("DS_VIEW pawn=%s camera=%s view=%s rotation=%s box=%s extent=%s response=%d focus=%s"),
                    *PC->Worker->GetActorLocation().ToString(),*PC->Worker->Camera->GetComponentLocation().ToString(),
                    *Eye.ToString(),*View.ToString(),*Initial->IntactMesh->Bounds.Origin.ToString(),*Initial->IntactMesh->Bounds.BoxExtent.ToString(),
                    int32(Initial->IntactMesh->GetCollisionResponseToChannel(DemolitionTrace)),PC->Focus ? *PC->Focus->StableId.ToString() : TEXT("none"));
            }
            if (!Expect(PC->Focus && PC->Focus->StableId == FirstId,TEXT("crosshair locks first glass case"))) return;
            Photo(TEXT("01_Worker.png"));
            break;
        case 1:
            Press(PC,EKeys::LeftMouseButton);
            {
                FTimerHandle HitCapture;
                W->GetTimerManager().SetTimer(HitCapture,FTimerDelegate::CreateWeakLambda(W,[](){ Photo(TEXT("04_Impact.png")); }),.24f,false);
            }
            break;
        case 2:
            if (!Expect(Bank->Progress(FirstId).LostHP == 12,TEXT("one real swing, one 12 HP hit"))) return;
            Press(PC,EKeys::B);
            {
                FTimerHandle Capture;
                W->GetTimerManager().SetTimer(Capture,FTimerDelegate::CreateWeakLambda(W,[](){ Photo(TEXT("02_Shop.png")); }),.28f,false);
            }
            break;
        case 3:
        {
            if (!Expect(PC->bMenu,TEXT("Enhanced Input B opens Slate shop"))) return;
            PC->ToggleMenu();
            for (int32 Tier = 1; Tier <= 3; ++Tier)
            {
                for (const auto& Pair : Site->Roots)
                {
                    auto* Root = Pair.Value.Get();
                    if (!Root || Root->Spec.MinTier > Tier || Root->GetActorLocation().Y > 1050) continue;
                    ClearRoot(Root,Bank,Tier);
                    if (Account->WalletGold >= UDemolitionCatalog::Tool(Tier+1).PriceGold) break;
                }
                UE_LOG(LogTemp,Display,TEXT("DS_PURCHASE tier=%d available=%lld price=%lld"),Tier+1,Account->WalletGold,UDemolitionCatalog::Tool(Tier+1).PriceGold);
                if (!Expect(Bank->Purchase(Tier+1),TEXT("purchased next tier with earned gold"))) return;
            }
            if (!Expect(Account->Validate(*PC->Save->Catalog),TEXT("wallet equals ledger minus 6660 G"))) return;
            PC->Choose(3);
            PC->Worker->Charge(true);
            if (!Expect(PC->TravelToPad(2) && PC->TravelToPad(0),TEXT("worker safely travels to platform and back"))) return;
            PC->Choose(4);
            if (!Expect(IsValid(PC->Machine),TEXT("summoned five-joint machine"))) return;
            auto* M = PC->Machine.Get();
            if (!Expect(FMath::IsNearlyEqual(FVector::Distance(M->Boom->GetComponentLocation(),M->Stick->GetComponentLocation()),380.,.05) &&
                FMath::IsNearlyEqual(FVector::Distance(M->Stick->GetComponentLocation(),M->Bucket->GetComponentLocation()),265.,.05) &&
                FMath::IsNearlyEqual(FVector::Distance(M->Bucket->GetComponentLocation(),M->Tooth(1)),105.,.05) &&
                FMath::IsNearlyEqual(FVector::Distance(M->Tooth(0),M->Tooth(2)),102.,.05),TEXT("link lengths 380/265/105 and tooth span 102 cm"))) return;
            PC->Worker->SetActorLocation(M->Chassis->GetComponentTransform().TransformPosition({60,-239,94}),false,nullptr,ETeleportType::TeleportPhysics);
            if (!Expect(PC->PossessionSwitch() && PC->Driving(),TEXT("enter and possess"))) return;
            M->Tracks->Speed = 110;
            if (!Expect(PC->PossessionSwitch() && !PC->Driving() && M->Tracks->Speed==0,TEXT("automatic exit brake"))) return;
            PC->Worker->SetActorLocation(M->Chassis->GetComponentTransform().TransformPosition({60,-239,94}),false,nullptr,ETeleportType::TeleportPhysics);
            if (!Expect(PC->PossessionSwitch() && PC->Driving(),TEXT("re-enter after braking"))) return;
            M->Tracks->Brake();
            TArray<AActor*> Walls;
            for (const auto& Local : {FVector(30,-238,96),FVector(30,238,96),FVector(-295,0,96)})
            {
                auto* Wall = W->SpawnActor<AActor>();
                UDemolitionWorldSubsystem::Shape(Wall,nullptr,"Cube",M->Chassis->GetComponentTransform().TransformPosition(Local),{1.2,1.2,2},FLinearColor::Red,true);
                Walls.Add(Wall);
            }
            if (!Expect(!PC->PossessionSwitch() && PC->Driving(),TEXT("all exits blocked, driver retained"))) return;
            for (AActor* A : Walls) A->Destroy();
            M->ToggleManual();
            M->Control(.4f,1,1,1,1);
            if (!Expect(M->CabYaw > 18 && M->BoomPitch > 44 && M->StickPitch > -90 && M->BucketPitch > -15,TEXT("cab and arm controls"))) return;
            PC->Summon();
            if (!Expect(PC->TravelToPad(2) && PC->TravelToPad(0) && PC->Driving(),TEXT("reset and transport while seated"))) return;
            PC->SetControlRotation(FRotator(-14,67,0));
            break;
        }
        case 4:
            BeforeScoop = Site->Earned;
            Photo(TEXT("03_Excavator.png"));
            Press(PC,EKeys::LeftMouseButton);
            Press(PC,EKeys::W);
            break;
        case 5:
            if (!Expect(!PC->Machine->Busy() && PC->Driving(),TEXT("scoop cycle complete"))) return;
            if (!Expect(PC->Machine->GetActorLocation().X > -164,TEXT("track movement via W"))) return;
            Press(PC,EKeys::RightMouseButton);
            break;
        case 6:
            if (!Expect(Site->Earned > BeforeScoop,TEXT("bucket strikes paid registered targets"))) return;
            if (!Expect(!PC->Machine->Busy() && PC->PossessionSwitch() && PC->GetPawn() == PC->Worker,TEXT("slam and safe exit"))) return;
            BeforeTravel = Account->WalletGold;
            PC->TravelToMap(1);
            return;
        case 7:
            if (!Expect(Account->CurrentMap == 1 && Account->WalletGold == BeforeTravel && Account->Owns(4) && Site->Earned == 0,
                        TEXT("White House loaded with shared balance and fresh map"))) return;
            PC->TravelToMap(2);
            return;
        case 8:
            if (!Expect(Account->CurrentMap == 2 && Account->WalletGold == BeforeTravel && Site->Earned == 0,TEXT("Hall loaded, independent progress"))) return;
            PC->TravelToMap(0);
            return;
        case 9:
        {
            auto* Restored = Site->Roots.FindRef(FirstId).Get();
            if (!Expect(Account->CurrentMap == 0 && Account->WalletGold == BeforeTravel && Site->Earned == BeforeTravel+6660 &&
                Restored && !Restored->IntactMesh->IsVisible(),TEXT("BM reloaded and progress restored"))) return;
            ClearRoot(Restored,Bank,4);
            if (!Expect(Account->WalletGold == BeforeTravel,TEXT("replay did not grant gold"))) return;
            UE_LOG(LogTemp,Display,TEXT("DS_SMOKE_PASS balance=%lld paid=%lld maps=BM-WH-FC-BM"),Account->WalletGold,Site->Earned);
            FPlatformMisc::RequestExitWithStatus(false,0);
            return;
        }
        default: return;
        }
        FTimerHandle Timer;
        W->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(W,[W](){ Advance(W); }),
            Step == 5 || Step == 6 ? 1.85f : .68f,false);
    }
}

void StartDemolitionPlaytest(UWorld* World)
{
    if (!FParse::Param(FCommandLine::Get(),TEXT("DemolitionSmoke"))) return;
    FTimerHandle Timer;
    World->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(World,[World](){ DemolitionPlaytest::Advance(World); }),
        FParse::Param(FCommandLine::Get(),TEXT("DemolitionShots")) ? 2.5f : .45f,false);
}
#endif
