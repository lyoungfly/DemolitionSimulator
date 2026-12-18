#if WITH_DEV_AUTOMATION_TESTS
#include "DemolitionPlayerController.h"
#include "DemolitionCharacter.h"
#include "DemolitionExcavatorPawn.h"
#include "DemolitionEconomy.h"
#include "DemolitionGameMode.h"
#include "DestructibleAssetActor.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "TimerManager.h"
#include "UnrealClient.h"

namespace FormalCheck
{
    static int32 Index = 0;
    static int64 Saved = 0;
    static FName Damaged;
    static bool Expect(bool Ok,const TCHAR* Test)
    {
        if (!Ok)
        {
            UE_LOG(LogTemp,Error,TEXT("DS_FORMAL_FAIL map=%d test=%s"),Index,Test);
            FPlatformMisc::RequestExitWithStatus(false,1);
        }
        return Ok;
    }

    static void Later(UWorld* W,float Delay,TFunction<void()> Func)
    {
        FTimerHandle Timer;
        W->GetTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(W,MoveTemp(Func)),Delay,false);
    }

    static void Travel(ADemolitionPlayerController* PC)
    {
        ++Index;
        PC->MenuAction(20+Index%3);
    }

    static void Walk(ADemolitionPlayerController* PC,int32 Waypoint,double Since)
    {
        // Exercise CharacterMovement, including steps and actual walk-in thresholds.
        // X,Y are UE centimetres. For a doorway the next scene's X interval
        // confirms transfer. Never reposition the pawn from the test.
        struct FStop { double X; double Y; double AfterX; double Z; };
        const TArray<TArray<FStop>> Routes = {
            {{1214,0,13500,0},{15400,0,26537,0},{26950,0,0,0}},
            {{-2680,0,16952,0},{17600,0,0,0},{17600,-590,21728,0},
             {21950,0,0,0},{21745,-265,17580,0},{17600,590,26045,0},{26500,40,0,0}},
            {{-6330,390,0,0},{-3340,390,0,813},{-3260,0,0,813},{-720,0,0,815}}
        };
        auto* W=PC->GetWorld();
        const auto P=PC->Worker->GetActorLocation();
        const auto Goal=Routes[Index][Waypoint];
        const FVector Delta(Goal.X-P.X,Goal.Y-P.Y,0);
        if (Goal.AfterX ? FMath::Abs(P.X-Goal.AfterX)<140 : (Delta.Size2D()<35 && FMath::Abs(P.Z-Goal.Z-92)<24))
        {
            UE_LOG(LogTemp,Display,TEXT("DS_WALK map=%d waypoint=%d at=%s"),Index,Waypoint,*P.ToString());
            if (++Waypoint==Routes[Index].Num())
            {
                if (Index<2) Travel(PC);
                else
                {
                    UE_LOG(LogTemp,Display,TEXT("DS_WALK_PASS"));
                    FPlatformMisc::RequestExitWithStatus(false,0);
                }
                return;
            }
            Since=W->GetTimeSeconds();
        }
        else
        {
            if (W->GetTimeSeconds()-Since>11)
            {
                UE_LOG(LogTemp,Display,TEXT("DS_WALK_BLOCKED map=%d waypoint=%d at=%s"),Index,Waypoint,*P.ToString());
                Expect(false,TEXT("walking route"));
                return;
            }
            PC->Worker->AddMovementInput(Delta.GetSafeNormal(),1.f);
        }
        W->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(PC,[PC,Waypoint,Since]()
            { Walk(PC,Waypoint,Since); }));
    }

    static void Inspect(UWorld* World)
    {
        auto* PC = Cast<ADemolitionPlayerController>(World->GetFirstPlayerController());
        if (!Expect(PC && PC->Bank && PC->Save && PC->Worker && !PC->Save->bPreview &&
            PC->Save->SlotPrefix.StartsWith(TEXT("DS_Audit_")),TEXT("isolated career controller"))) return;
        auto* S = PC->Save->State.Get();
        auto* Site = PC->Site.Get();
        const int32 Map = Index%3;
        const int32 Amount[] = {308,184,560};
        const int64 Gold[] = {69230,34901,89683};
        if (!Expect(S->CurrentMap==Map && Site->Roots.Num()==Amount[Map] && Site->ContractValue==Gold[Map] &&
            World->GetMapName().EndsWith(UDemolitionCatalog::MapName(Map)),TEXT("correct physical level and contract"))) return;
        UE_LOG(LogTemp,Display,TEXT("DS_FORMAL_LOAD %s roots=%d gold=%lld pawn=%s"),*World->GetMapName(),
               Site->Roots.Num(),Site->ContractValue,*PC->Worker->GetActorLocation().ToString());
        if (FParse::Param(FCommandLine::Get(),TEXT("DemolitionWalkCheck")))
        {
            Walk(PC,0,World->GetTimeSeconds());
            return;
        }
        if (FParse::Param(FCommandLine::Get(),TEXT("DemolitionLoadShots")))
        {
            const bool Inside=Map==0 || FParse::Param(FCommandLine::Get(),TEXT("DemolitionInterior"));
            const FVector Positions[] = {{-5070,560,390},{-6210,810,532},{-9850,265,860}};
            const FVector Targets[] = {{140,0,1090},{-1210,0,965},{-620,0,1430}};
            const float FOV[] = {76,68,56};
            const FVector Interior[] = {{12950,0,422},{25875,300,208},{-887,0,1080}};
            const FVector Detail[] = {{15700,0,1120},{26990,-75,330},{230,0,1245}};
            const float IndoorFov[] = {105,83,78};
            const FVector Eye=Inside ? Interior[Map] : Positions[Map];
            const FVector Target=Inside ? Detail[Map] : Targets[Map];
            auto* Cam = World->SpawnActor<ACameraActor>(Eye,(Target-Eye).Rotation());
            Cam->GetCameraComponent()->SetFieldOfView(Inside ? IndoorFov[Map] : FOV[Map]);
            PC->SetViewTarget(Cam);
            Later(World,3.2f,[PC,World,Map]()
            {
                const FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Phase4")/
                    (UDemolitionCatalog::MapName(Map)+TEXT(".png")));
                FScreenshotRequest::RequestScreenshot(Path,false,false,false,FIntRect(),true);
                Later(World,.8f,[PC,Map]()
                {
                    if (Map<2) Travel(PC);
                    else
                    {
                        UE_LOG(LogTemp,Display,TEXT("DS_FORMAL_SHOTS_PASS"));
                        FPlatformMisc::RequestExitWithStatus(false,0);
                    }
                });
            });
            return;
        }
        if (Index==3)
        {
            auto* R = Site->Roots.FindRef(Damaged).Get();
            if (!Expect(R && !R->IntactMesh->IsVisible() && Site->Earned>0 && S->WalletGold==Saved && S->Owns(4) &&
                PC->Save->LoadLatest() && PC->Save->State->WalletGold==Saved &&
                PC->Save->State->Entries.FindChecked(Damaged).DamageBP==10000,TEXT("cross-map restore and disk ledger"))) return;
            PC->Bank->Account=PC->Save->State;
            UE_LOG(LogTemp,Display,TEXT("DS_FORMAL_PASS BM-WH-FC-BM wallet=%lld restored=%s"),Saved,*Damaged.ToString());
            FPlatformMisc::RequestExitWithStatus(false,0);
            return;
        }
        if (!Expect(Site->Earned==0 && S->WalletGold==Saved,TEXT("wallet shared, fresh progress per map"))) return;
        if (Map==0)
        {
            // Use only legal attacks and purchases. Leave progress on BM and
            // verify it is still there after travel through the other maps.
            for (int32 Tier=1; Tier<=3; ++Tier)
            {
                for (auto& Pair : Site->Roots)
                {
                    auto* R = Pair.Value.Get();
                    if (!R || R->Spec.MinTier>Tier) continue;
                    for (int32 K=0; K<200 && PC->Bank->Progress(Pair.Key).DamageBP<10000; ++K)
                        if (!R->Impact(Tier,UDemolitionCatalog::Tool(Tier).BaseDamage,R->GetActorLocation(),FVector::ForwardVector,0)) break;
                    if (Damaged.IsNone() && PC->Bank->Progress(Pair.Key).DamageBP==10000) Damaged=Pair.Key;
                    for (UStaticMeshComponent* C : R->Chunks)
                        if (C->IsVisible()) R->Impact(Tier,UDemolitionCatalog::Tool(Tier).BaseDamage,C->Bounds.Origin,FVector::ForwardVector,0,C);
                    if (S->WalletGold>=UDemolitionCatalog::Tool(Tier+1).PriceGold) break;
                }
                if (!Expect(PC->Bank->Purchase(Tier+1),TEXT("earn and buy"))) return;
            }
        }
        if (!Expect(S->Owns(4),TEXT("owned equipment retained"))) return;
        for (int32 I : {1,2,0})
            if (!Expect(PC->TravelToPad(I),TEXT("worker landing"))) return;
        PC->Summon();
        if (!Expect(PC->Machine!=nullptr,TEXT("summon on physical floor"))) return;
        if (!Expect(PC->PossessionSwitch(),TEXT("enter excavator"))) return;
        for (int32 I : {1,2,0})
            if (!Expect(PC->TravelToPad(I) && PC->Driving(),TEXT("vehicle landing with driver"))) return;
        const FName TargetIds[] = {TEXT("BM.South.BM_01.0001"),TEXT("WH.Residence.WH_01.0001"),TEXT("FC.Taihe.FC_01.0001")};
        const FName Id = TargetIds[Map];
        PC->Focus=Site->Roots.FindRef(Id).Get();
        if (!Expect(PC->Focus && PC->Bank->Progress(Id).LostHP==0 && PC->TravelToTarget(),TEXT("position for heavy strike"))) return;
        PC->Machine->Strike(true);
        Later(World,1.85f,[PC,Id,Map]()
        {
            const int32 Lost=PC->Bank->Progress(Id).LostHP;
            if (!Expect(Lost>0,TEXT("bucket contact on selected target"))) return;
            UE_LOG(LogTemp,Display,TEXT("DS_FORMAL_STRIKE target=%s lost_hp=%d"),*Id.ToString(),Lost);
            if (!Expect(PC->TravelToPad(0) && PC->PossessionSwitch() && !PC->Driving(),TEXT("safe exit at entrance"))) return;
            UE_LOG(LogTemp,Display,TEXT("DS_FORMAL_PADS map=%d walk=3 drive=3 exit=1"),Map);
            Saved=PC->Save->State->WalletGold;
            Travel(PC);
        });
    }
}

void StartFormalCheck(UWorld* World)
{
    if (!FParse::Param(FCommandLine::Get(),TEXT("DemolitionFormalCheck"))) return;
    FormalCheck::Later(World,.55f,[World](){ FormalCheck::Inspect(World); });
}
#endif

