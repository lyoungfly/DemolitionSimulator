#if WITH_DEV_AUTOMATION_TESTS
#include "DemolitionPlayerController.h"
#include "DemolitionCharacter.h"
#include "DemolitionExcavatorPawn.h"
#include "DemolitionEconomy.h"
#include "DestructibleAssetActor.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/EngineVersion.h"
#include "InputKeyEventArgs.h"
#include "RHIGlobals.h"
#include "DynamicRHI.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "AudioDevice.h"
#include "ISubmixBufferListener.h"
#include "DemolitionAudioSubsystem.h"
#include "GameFramework/SpringArmComponent.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"

// Standalone-only. The live sequence uses Enhanced Input, shop actions, the G
// positioning helper and the actual weapon/teeth sweeps. The exhaustive ledger
// replay is a separate, unmeasured contact test after the player sequence.
namespace DS5
{
    using FPC = ADemolitionPlayerController;
    using FRoot = ADestructibleAssetActor;
    struct FStep { FString Label; TFunction<bool(float)> Run; };
    struct FSample { uint64 Frame; double Ms; int32 Awake; int32 Tier; };
    static TArray<FStep> Steps;
    static TArray<FSample> Samples;
    static TWeakObjectPtr<FPC> Controller;
    static int32 Visit = 0, Cursor = 0, Skip = 0;
    static bool Failed = false, Measuring = false, Leaving = false, Restoring = false;
    static int64 LastBalance = 0;
    static double Started = -1, LastWall = 0;
    static FGuid CareerId;
    static FName TargetId;
    static FString Folder;
    static bool FinalRun=false;
    static void CheckLiftC(bool High,bool Temporary,const TCHAR* Reason);
    static int32 Map() { return Visit % 3; }
    static FString Code() { return UDemolitionCatalog::MapCode(Map()); }
    static FPC* PC() { return Controller.Get(); }
    static UDemolitionSaveGame* Account() { return PC()->Save->State.Get(); }
    static UDemolitionWorldSubsystem* Site() { return PC()->Site.Get(); }
    static FRoot* Root(FName Id) { return Site()->Roots.FindRef(Id).Get(); }
    static const FRootProgress& Progress(FName Id) { return PC()->Bank->Progress(Id); }
    static double Now() { return PC()->GetWorld()->GetTimeSeconds(); }
    static int32 Tier() { return PC()->Driving() ? 4 : PC()->Worker->CurrentTier; }
    static const int32 Count[] = {308,184,560};
    static const int64 Value[] = {69230,34901,89683};
    static const TCHAR* Shots[] = {
        TEXT(""),TEXT("01_BM_SouthPortico_Excavator"),TEXT("02_BM_Exhibit_Hammer"),
        TEXT("03_WH_Interior_Demolition"),TEXT("04_WH_SouthPortico_Excavator"),
        TEXT("05_FC_HallOfSupremeHarmony_Excavator"),TEXT("06_FC_ThroneHall_CareerShop")
    };

    static bool Check(bool Ok, const FString& What)
    {
        if (!Ok && !Failed)
        {
            Failed = true;
            UE_LOG(LogTemp,Error,TEXT("DS5_FAIL visit=%d step=%d %s : %s"),Visit,Cursor,
                Steps.IsValidIndex(Cursor) ? *Steps[Cursor].Label : TEXT("load"),*What);
            FPlatformMisc::RequestExitWithStatus(false,1);
        }
        return Ok;
    }

    static void Event(const FString& Kind,const FString& Detail=FString())
    {
        UE_LOG(LogTemp,Display,TEXT("DS5_EVENT kind=%s map=%s frame=%llu t=%.3f tier=%d wallet=%lld earned=%lld mask=%d entries=%d awake=%d combo=%d popups=%d chain_count=%d chain_gold=%lld %s"),
            *Kind,*Code(),GFrameCounter,Now(),Tier(),Account()->WalletGold,Site()->Earned,Account()->OwnedMask,
            Account()->Entries.Num(),Site()->AwakeDebris(),Site()->Combo,Site()->Popups.Num(),
            Site()->StructuralBreaks,Site()->StructuralGold,*Detail);
    }

    static void Poll(const FString& Label,TFunction<bool(float)> Action)
    {
        Steps.Add({Label,MoveTemp(Action)});
    }

    static void After(float Seconds,const FString& Label,TFunction<void()> Action)
    {
        Poll(Label,[Seconds,Action=MoveTemp(Action)](float Elapsed)
        {
            if (Elapsed < Seconds) return false;
            Action();
            return true;
        });
    }

    static void Key(FKey K, bool Down)
    {
        PC()->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),
            K,Down ? IE_Pressed : IE_Released,FPlatformTime::Cycles64()));
    }

    static void Press(FKey K,float Duration=.075f)
    {
        After(.045f,K.ToString(),[K](){ Key(K,true); });
        After(Duration,K.ToString(),[K](){ Key(K,false); });
    }

    static void Capture(int32 Index)
    {
        const auto Size = PC()->GetWorld()->GetGameViewport()->Viewport->GetSizeXY();
        if (!Check(PC()->GetWorld()->GetGameViewport()->ViewModeIndex==VMI_Lit && Size == FIntPoint(1600,900) && (Index == 6 ? PC()->bMenu :
            !PC()->bMenu && Site()->Combo > 0 && !Site()->Popups.IsEmpty()),TEXT("viewport, HUD or live reward missing"))) return;
        const FString Name = FString(Shots[Index])+TEXT(".png");
        Event(TEXT("capture"),FString::Printf(TEXT("file=%s menu=%d target=%s"),*Name,PC()->bMenu,*TargetId.ToString()));
        FScreenshotRequest::RequestScreenshot(Folder/Name,true,false,false,FIntRect(),true);
        Skip = 2; // Readback and PNG encoding are not ordinary gameplay frames.
    }

    static void BeginSamples()
    {
        After(2.2f,TEXT("warmup"),[](){
            Samples.Reset();
            Skip = 0;
            LastWall = FPlatformTime::Seconds();
            Measuring = true;
            Event(TEXT("sample_start"));
        });
    }

    static void EndSamples()
    {
        After(1.2f,TEXT("end live sequence"),[](){
            Measuring = false;
            FString Csv(TEXT("frame,wall_ms,awake_rigid_bodies,tier\n"));
            for (const auto& S : Samples)
                Csv += FString::Printf(TEXT("%llu,%.6f,%d,%d\n"),S.Frame,S.Ms,S.Awake,S.Tier);
            Check(FFileHelper::SaveStringToFile(Csv,*(Folder/(Code()+TEXT("_frames.csv"))),
                FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM),TEXT("write frame trace"));
            Event(TEXT("sample_end"),FString::Printf(TEXT("frames=%d"),Samples.Num()));
            Check(Site()->StructuralBreaks > 0 && Site()->StructuralGold > 0 && Account()->Owns(4) &&
                Account()->Validate(*PC()->Save->Catalog),TEXT("structural payout and ledger"));
        });
    }

    static void Locate(FName Id)
    {
        After(.08f,Id.ToString(),[Id](){
            TargetId = Id;
            auto* A = Root(Id);
            if (!Check(A && !A->bTrainingProxy && A->bHasAccess && Progress(Id).DamageBP < 10000,Id.ToString())) return;
            PC()->Focus = A;
            PC()->MenuAction(40);
            const auto At = PC()->GetPawn()->GetActorLocation();
            Check(FVector::Dist2D(A->WorkPosition.GetLocation(),At)<5,TEXT("G reached requested target ")+Id.ToString()+TEXT(" at ")+At.ToString());
            Event(TEXT("position"),TEXT("id=")+Id.ToString());
        });
        After(.30f,TEXT("position settled"),[](){
            auto* A = Root(TargetId);
            const auto At = PC()->GetPawn()->GetActorLocation();
            UE_LOG(LogTemp,Display,TEXT("DS5_AIM %s at=%s view=%s desired=%s focus=%s"),*TargetId.ToString(),
                *At.ToString(),*PC()->GetControlRotation().ToString(),*A->WorkPosition.GetLocation().ToString(),
                PC()->Focus ? *PC()->Focus->StableId.ToString() : TEXT("none"));
            Check(FVector::Dist2D(A->WorkPosition.GetLocation(),At)<10,TEXT("stable after work deck movement"));
            if (FinalRun) CheckLiftC(false,A->bNeedsDeck,TEXT("target"));
        });
    }

    static void Buy(int32 Level)
    {
        Press(EKeys::B);
        After(.08f,TEXT("shop purchase"),[Level](){
            const int64 Before = Account()->WalletGold;
            const int64 Price = UDemolitionCatalog::Tool(Level).PriceGold;
            if (!Check(PC()->bMenu && !Account()->Owns(Level) && Before >= Price,TEXT("shop or earned balance"))) return;
            PC()->MenuAction(Level);
            Check(!PC()->bMenu && Account()->Owns(Level) && Before-Price == Account()->WalletGold &&
                  Account()->Validate(*PC()->Save->Catalog),TEXT("purchase conservation"));
            Event(TEXT("purchase"),FString::Printf(TEXT("level=%d before=%lld price=%lld"),Level,Before,Price));
        });
        if (Level < 4)
        {
            Press(EKeys::One);
            After(.05f,TEXT("switch to fist"),[](){ Check(Tier()==1,TEXT("key 1")); });
            Press(Level==2 ? EKeys::Two : EKeys::Three);
            After(.05f,TEXT("equip"),[Level](){
                Check(Tier()==Level && PC()->Worker->ToolMesh->GetStaticMesh(),TEXT("number key equip and original GLB"));
                Event(TEXT("equip"));
            });
        }
    }

    static void AimAtPiece(bool Loose)
    {
        auto* A = Root(TargetId);
        const auto& P = Progress(TargetId);
        const FVector Eye = PC()->Worker->Camera->GetComponentLocation();
        double Best = DBL_MAX;
        FVector Aim = Eye;
        for (int32 I=0; I<A->Chunks.Num(); ++I)
        {
            auto* C = A->Chunks[I].Get();
            if (!C->IsVisible() || P.ZoneStage[I] != (Loose ? 1 : 0)) continue;
            FVector Point;
            const float D = C->GetClosestPointOnCollision(Eye,Point);
            if (D < 0 || D >= Best) continue;
            Best = D;
            Aim = D > .5 ? Point : C->Bounds.Origin;
        }
        if (Best < DBL_MAX) PC()->SetControlRotation((Aim-Eye).Rotation());
    }

    // Left mouse is held across the normal cooldown, with no injected damage.
    static void Hand(FName Id,int32 Level,int32 Photo=0,bool Charge=false)
    {
        Locate(Id);
        if (Level==3) Press(EKeys::Three);
        if (Level==2) Press(EKeys::Two);
        if (Photo==3)
        {
            Press(EKeys::S,.23f);
            After(.38f,TEXT("frame the desk"),[Id](){
                const auto Eye=PC()->Worker->Camera->GetComponentLocation();
                PC()->SetControlRotation((Root(Id)->WorkContact-Eye).Rotation());
                UE_LOG(LogTemp,Display,TEXT("DS5_DESK %s reach=%.1f"),*Eye.ToString(),FVector::Distance(Eye,Root(Id)->WorkContact));
            });
        }
        if (Charge)
        {
            After(.10f,TEXT("start charge"),[](){ Key(EKeys::RightMouseButton,true); });
            After(.84f,TEXT("full charge"),[](){
                Check(PC()->Worker->Busy() && !PC()->Worker->Charging(),TEXT("automatic release at 0.75 s"));
                Key(EKeys::RightMouseButton,false);
            });
            After(.60f,TEXT("heavy hit"),[Id](){
                const int32 Lost=Progress(Id).LostHP;
                Event(TEXT("charged_hit"),FString::Printf(TEXT("id=%s lost_hp=%d"),*Id.ToString(),Lost));
                Check(Lost==324,TEXT("charged sledge contact"));
            });
        }
        After(.06f,TEXT("attack"),[Level](){
            Check(Tier()==Level && !PC()->Driving(),TEXT("equipped hand tool"));
            Key(EKeys::LeftMouseButton,true);
        });
        Poll(TEXT("hand ")+Id.ToString(),[Id,Level,Photo,Charge,Previous=0,At=-1.,Taken=false,Finisher=0](float Elapsed) mutable
        {
            const auto& P = Progress(Id);
            if (P.LostHP!=Previous)
            {
                float Wear = 0;
                auto* Mesh = Root(Id)->IntactMesh.Get();
                for (int32 I=0; I<Mesh->GetNumMaterials(); ++I)
                    if (auto* MID = Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(I)))
                        Wear = FMath::Max(Wear,MID->K2_GetScalarParameterValue(TEXT("Damage")));
                Event(TEXT("hand_hit"),FString::Printf(TEXT("id=%s lost_hp=%d damage_bp=%d fracture_bp=%d paid=%lld wear=%.4f"),
                    *Id.ToString(),P.LostHP,P.DamageBP,P.FractureBP,P.PaidGold,Wear));
                if (Level==1 && Previous==0)
                    Check(P.LostHP==12 && Wear>=.30f && Site()->Popups.Num()>0,TEXT("fist, crack material and cash popup"));
                if (Level==2 && Previous==0) Check(P.LostHP==60,TEXT("mallet base damage"));
                Previous=P.LostHP;
                if (Photo && At<0 && P.DamageBP>=6500) At=Now();
                if (Charge && P.DamageBP>=6500 && Finisher==0)
                {
                    Key(EKeys::LeftMouseButton,false);
                    Finisher=1;
                }
                if (!Photo && P.DamageBP>=6500 && P.DamageBP<10000) AimAtPiece(false);
            }
            if (Photo && !Taken && At>=0 && Now()-At>.23)
            {
                Capture(Photo);
                Taken=true;
                if (P.DamageBP<10000) AimAtPiece(false);
            }
            if (P.DamageBP==10000 && (!Photo || Taken))
            {
                Key(EKeys::LeftMouseButton,false);
                if (Charge)
                {
                    Check(Finisher==3,TEXT("sledge finishing blow was fully charged"));
                    Event(TEXT("charged_finish"),TEXT("id=")+Id.ToString());
                }
                Event(TEXT("hand_break"),TEXT("id=")+Id.ToString());
                if (Level==1) Check(Site()->AwakeDebris()>0,TEXT("fist released physics bodies"));
                return true;
            }
            if (Finisher==1 && !PC()->Worker->Busy())
            {
                Key(EKeys::RightMouseButton,true);
                Finisher=2;
            }
            if (Finisher==2 && !PC()->Worker->Charging() && PC()->Worker->Busy())
            {
                Key(EKeys::RightMouseButton,false);
                Finisher=3;
            }
            if (Finisher==3 && !PC()->Worker->Busy() && !PC()->IsInputKeyDown(EKeys::RightMouseButton))
                Finisher=1;
            if (Elapsed>3.5f && P.DamageBP>=6500 && P.DamageBP<10000) AimAtPiece(false);
            if (Elapsed>13)
                Check(false,Id.ToString()+TEXT(" hand attack stopped at ")+LexToString(P.LostHP)+TEXT(" focus ")+
                    (PC()->Focus ? PC()->Focus->StableId.ToString() : TEXT("none")));
            return false;
        });
        Poll(TEXT("recover"),[](float){ return !PC()->Worker->Busy(); });
    }

    static void FollowUp()
    {
        Press(EKeys::B);
        After(.08f,TEXT("collect coarse stone"),[](){
            Check(PC()->bMenu,TEXT("recall menu"));
            PC()->MenuAction(12);
            Event(TEXT("recall"));
        });
        After(.16f,TEXT("aim at coarse stone"),[](){
            AimAtPiece(true);
            Key(EKeys::LeftControl,true);
        });
        After(.18f,TEXT("strike a coarse stone"),[](){
            AimAtPiece(true);
            Key(EKeys::LeftMouseButton,true);
        });
        Poll(TEXT("follow-up"),[](float Elapsed){
            const auto& P=Progress(TargetId);
            if (P.FractureBP > 5000)
            {
                Key(EKeys::LeftMouseButton,false);
                Key(EKeys::LeftControl,false);
                Event(TEXT("follow_up"),FString::Printf(TEXT("id=%s fracture_bp=%d paid=%lld"),
                    *TargetId.ToString(),P.FractureBP,P.PaidGold));
                return true;
            }
            AimAtPiece(true);
            Check(Elapsed<7,TEXT("no second-stage stone hit"));
            return false;
        });
        Poll(TEXT("recover from follow-up"),[](float){ return !PC()->Worker->Busy(); });
    }

    static void Drive()
    {
        After(.1f,TEXT("entrance"),[](){ Check(PC()->TravelToPad(0),TEXT("approach vehicle pad")); });
        if (Map()==0) Buy(4);
        Press(EKeys::Four);
        After(.15f,TEXT("vehicle ready"),[](){
            auto* M=PC()->Machine.Get();
            if (!Check(IsValid(M),TEXT("4 summons excavator"))) return;
            Check(FMath::IsNearlyEqual(FVector::Dist(M->Boom->GetComponentLocation(),M->Stick->GetComponentLocation()),380.,.1) &&
                  FMath::IsNearlyEqual(FVector::Dist(M->Stick->GetComponentLocation(),M->Bucket->GetComponentLocation()),265.,.1) &&
                  FMath::IsNearlyEqual(FVector::Dist(M->Bucket->GetComponentLocation(),M->Tooth(1)),105.,.1),TEXT("joint dimensions"));
            Event(TEXT("summon"));
        });
        Press(EKeys::E);
        After(.12f,TEXT("possess"),[](){
            Check(PC()->Driving() && PC()->Worker->GetAttachParentActor()==PC()->Machine,TEXT("E seated"));
            Event(TEXT("enter"));
        });
        Press(EKeys::W,.32f);
        After(.05f,TEXT("tracks"),[](){
            const float Speed = PC()->Machine->Tracks->Speed;
            Event(TEXT("drive"),FString::Printf(TEXT("speed_cm_s=%.2f"),Speed));
            Check(Speed>0,TEXT("W and floor traction"));
        });
        Press(EKeys::SpaceBar);
        Press(EKeys::C);
        // Exercise all four articulated axes before resetting at the target.
        After(.05f,TEXT("arm keys"),[](){ for (auto K:{EKeys::L,EKeys::I,EKeys::U,EKeys::N}) Key(K,true); });
        After(.26f,TEXT("arm motion"),[](){
            for (auto K:{EKeys::L,EKeys::I,EKeys::U,EKeys::N}) Key(K,false);
            auto* M=PC()->Machine.Get();
            Check(M->CabYaw>5 && M->BoomPitch>36 && M->StickPitch>-100 && M->BucketPitch>-36 && M->Tracks->Speed==0,TEXT("articulated controls"));
            Event(TEXT("joints"),FString::Printf(TEXT("yaw=%.2f boom=%.2f stick=%.2f bucket=%.2f"),M->CabYaw,M->BoomPitch,M->StickPitch,M->BucketPitch));
        });
        if (FinalRun)
        {
            Press(EKeys::C);
            After(.1f,TEXT("return to smart"),[](){
                Check(!PC()->Machine->bManual,TEXT("C restored smart aiming"));
                Event(TEXT("smart"));
            });
        }
        else Press(EKeys::V);
    }

    static void Bucket(FName Id,int32 Photo,float Yaw,float Pitch)
    {
        Locate(Id);
        After(.05f,TEXT("orbit"),[Yaw,Pitch](){
            Check(PC()->Machine->bWideView,TEXT("V wide orbit"));
            PC()->SetControlRotation(FRotator(Pitch,PC()->Machine->GetActorRotation().Yaw+Yaw,0));
        });
        After(.85f,TEXT("settle camera"),[](){});
        Poll(TEXT("bucket ")+Id.ToString(),[Id,Photo,Old=0,Down=false,Next=-1.,At=-1.,Taken=false](float Elapsed) mutable
        {
            const auto& P = Progress(Id);
            if (P.LostHP!=Old)
            {
                Event(TEXT("bucket_hit"),FString::Printf(TEXT("id=%s lost_hp=%d damage_bp=%d paid=%lld"),
                    *Id.ToString(),P.LostHP,P.DamageBP,P.PaidGold));
                Old=P.LostHP;
                if (P.DamageBP==10000) At=Now();
            }
            if (Down && Now()>Next-1.55) { Key(EKeys::RightMouseButton,false); Down=false; }
            if (At>=0)
            {
                if (Photo && !Taken && Now()-At>.61)
                {
                    Check(Site()->AwakeDebris()>0 && Site()->StructuralBreaks>0,TEXT("active collapse at capture"));
                    Capture(Photo);
                    Taken=true;
                }
                if (Now()-At>1.55 && !PC()->Machine->Busy()) return true;
            }
            else if (!PC()->Machine->Busy() && Now()>=Next && !Down)
            {
                Key(EKeys::RightMouseButton,true);
                Down=true;
                Next=Now()+1.68;
            }
            Check(Elapsed<14,TEXT("bucket failed on ")+Id.ToString()+TEXT(" HP lost ")+LexToString(Old));
            return false;
        });
    }

    static void ExitVehicle()
    {
        After(.15f,TEXT("return for exit"),[](){ Check(PC()->TravelToPad(0) && PC()->Driving(),TEXT("return to open ground")); });
        Press(EKeys::SpaceBar);
        Press(EKeys::E);
        After(.38f,TEXT("safe exit"),[](){
            auto* W=PC()->Worker.Get();
            Check(!PC()->Driving() && PC()->GetPawn()==W && !W->IsHidden() && W->GetActorEnableCollision() &&
                  W->GetCharacterMovement()->IsMovingOnGround(),TEXT("E safe dismount"));
            Event(TEXT("exit"));
        });
    }

    static void Live()
    {
        BeginSamples();
        if (Map()==0)
        {
            Hand("BM.Exhibit.BM_12.0001",1);
            Buy(2);
            for (int32 I=1; I<=7; ++I)
                Hand(FName(*FString::Printf(TEXT("BM.Court.BM_08.%04d"),I)),2);
            Buy(3);
            Hand("BM.Exhibit.BM_13.0001",3,2,true);
            FollowUp();
            Hand("BM.Exhibit.BM_14.0001",3);
            Drive();
            Bucket("BM.South.BM_01.0004",1,-34,8);
            After(.2f,TEXT("pediment"),[](){
                Check(Progress("BM.South.BM_05.0001").DamageBP==10000,TEXT("pediment chain"));
                Event(TEXT("pediment"));
            });
        }
        if (Map()==1)
        {
            Hand("WH.Oval.WH_17.0001",3,3);
            Hand("WH.East.WH_13.0001",2);
            Drive();
            Bucket("WH.Residence.WH_01.0003",0,-25,-5);
            Bucket("WH.Residence.WH_01.0002",4,37,-4);
            After(.2f,TEXT("balcony"),[](){
                Check(Progress("WH.Residence.WH_03.0001").DamageBP==10000,TEXT("balcony chain"));
                Event(TEXT("balcony"));
            });
        }
        if (Map()==2)
        {
            Locate("FC.Taihe.FC_21.0001");
            Press(EKeys::B);
            After(.45f,TEXT("career center"),[](){ Capture(6); });
            Press(EKeys::B);
            After(.26f,TEXT("close shop"),[](){ Check(!PC()->bMenu,TEXT("shop closed")); });
            Hand("FC.Taihe.FC_25.0001",1);
            Hand("FC.Taihe.FC_12.0001",2);
            Drive();
            Bucket("FC.Taihe.FC_01.0025",5,-18,8);
            After(2.5f,TEXT("upper and lower roofs"),[](){
                auto Broken = [](FName Type){
                    int32 N=0;
                    for (const auto& Pair:Account()->Entries)
                        N += Pair.Value.TypeId==Type && Pair.Value.DamageBP==10000;
                    return N;
                };
                const int32 Posts=Broken("FC_07"), Lower=Broken("FC_13"), Upper=Broken("FC_14");
                Event(TEXT("eaves"),FString::Printf(TEXT("posts=%d lower=%d upper=%d"),Posts,Lower,Upper));
                Check(Posts && Lower && Upper,TEXT("red columns and both roof tiers"));
            });
        }
        ExitVehicle();
        EndSamples();
    }

    // This fast second pass deliberately skips input/cooldowns. It exercises all
    // remaining registered actors, their actual GLB chunks and the normal ledger.
    // It never sets HP, the wallet, equipment or zone stages directly.
    static void Exhaustive()
    {
        After(.05f,TEXT("audit boundary"),[](){ Event(TEXT("bulk_start")); });
        Poll(TEXT("full contact coverage"),[Ids=TArray<FName>(),Index=0,Contacts=0](float) mutable
        {
            if (Ids.IsEmpty())
            {
                Site()->Roots.GetKeys(Ids);
                Ids.Sort(FNameLexicalLess());
            }
            for (int32 Batch=0; Batch<5 && Index<Ids.Num(); ++Batch)
            {
                const FName Id=Ids[Index++];
                auto* A=Root(Id);
                const auto& Tool=UDemolitionCatalog::Tool(4);
                if (!Check(A && !A->bTrainingProxy,Id.ToString())) return false;
                while (Progress(Id).DamageBP<10000)
                {
                    if (!Check(A->Impact(4,Tool.BaseDamage,A->WorkContact,FVector::ForwardVector,Tool.ImpulseKgCmPerS),TEXT("impact ")+Id.ToString())) return false;
                    ++Contacts;
                }
                for (UStaticMeshComponent* C : A->Chunks)
                    if (C->IsVisible())
                    {
                        if (!Check(A->Impact(4,Tool.BaseDamage,C->Bounds.Origin,FVector::ForwardVector,0,C),TEXT("piece ")+Id.ToString())) return false;
                        ++Contacts;
                    }
                if (!Check(Progress(Id).PaidGold==A->Spec.ValueGold && Progress(Id).FractureBP==10000,TEXT("full payout ")+Id.ToString())) return false;
            }
            if (Index < Ids.Num()) return false;
            Event(TEXT("bulk_end"),FString::Printf(TEXT("roots=%d contacts=%d"),Index,Contacts));
            LastBalance=Account()->WalletGold;
            Check(Site()->Earned==Value[Map()] && Account()->Validate(*PC()->Save->Catalog),TEXT("full contract conservation"));
            return true;
        });
        Press(EKeys::F5);
        After(.2f,TEXT("save slots"),[](){
            Event(TEXT("save"));
            Restoring=true;
            Leaving=true;
            Key(EKeys::F9,true);
        });
    }

    static void CheckRestore()
    {
        After(.65f,TEXT("disk restore"),[](){
            const int64 Seq=Account()->CommitSeq;
            const int64 Balance=Account()->WalletGold;
            int32 Replays=0, Retired=0;
            if (!Check(Balance==LastBalance && Account()->OwnedMask==15 && Site()->Earned==Value[Map()] &&
                Account()->RunId==CareerId && Account()->Validate(*PC()->Save->Catalog),TEXT("restored ledger"))) return;
            for (const auto& Pair:Site()->Roots)
            {
                auto* A=Pair.Value.Get();
                const auto& P=Progress(Pair.Key);
                if (!Check(A && !A->IntactMesh->IsVisible() && A->Chunks.Num()==P.ZoneStage.Num() &&
                    P.DamageBP==10000 && P.FractureBP==10000 && P.PaidGold==A->Spec.ValueGold,TEXT("restore ")+Pair.Key.ToString())) return;
                for (UStaticMeshComponent* C:A->Chunks)
                {
                    if (!Check(!C->IsVisible() && !C->IsCollisionEnabled(),TEXT("spent GLB chunk"))) return;
                    ++Retired;
                }
                if (!Check(!A->Impact(4,1275,A->WorkContact,FVector::DownVector,0),TEXT("replay refused"))) return;
                ++Replays;
            }
            Check(Account()->WalletGold==Balance && Account()->CommitSeq==Seq && Site()->Popups.IsEmpty() &&
                !Site()->Combo && !Site()->StructuralGold,TEXT("no duplicate gold or state mutations"));
            Event(Visit==3 ? TEXT("return_check") : TEXT("disk_check"),
                FString::Printf(TEXT("rejected=%d retired=%d replay_gold=%lld"),Replays,Retired,Account()->WalletGold-Balance));
        });
        if (Visit==3)
        {
            After(.35f,TEXT("finish"),[](){
                if (!Check(Account()->Entries.Num()==1052 && LastBalance==193814-6660,TEXT("final career totals"))) return;
                FString Csv(TEXT("stable_id,lost_hp,damage_bp,fracture_bp,paid_gold,zones\n"));
                TArray<FName> Ids;
                Account()->Entries.GetKeys(Ids);
                Ids.Sort(FNameLexicalLess());
                for (FName Id:Ids)
                {
                    const auto& P=Progress(Id);
                    Csv+=FString::Printf(TEXT("%s,%d,%d,%d,%lld,%d\n"),*Id.ToString(),P.LostHP,P.DamageBP,P.FractureBP,P.PaidGold,P.ZoneStage.Num());
                }
                if (!Check(FFileHelper::SaveStringToFile(Csv,*(Folder/TEXT("ledger.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM),TEXT("ledger export"))) return;
                Event(TEXT("complete"));
                Leaving=true;
                UE_LOG(LogTemp,Display,TEXT("DS5_PASS"));
                FPlatformMisc::RequestExitWithStatus(false,0);
            });
        }
        else
        {
            Press(EKeys::B);
            After(.1f,TEXT("switch contract"),[](){
                if (!Check(PC()->bMenu,TEXT("B before travel"))) return;
                Restoring=false;
                Leaving=true;
                ++Visit;
                PC()->MenuAction(20+Map());
            });
        }
    }

    static void Tick()
    {
        if (Failed || Leaving || !PC()) return;
        const double Wall=FPlatformTime::Seconds();
        if (Measuring)
        {
            if (Skip>0) --Skip;
            else Samples.Add({GFrameCounter,(Wall-LastWall)*1000.,Site()->AwakeDebris(),Tier()});
            LastWall=Wall;
        }
        if (!Check(Steps.IsValidIndex(Cursor),TEXT("unexpected end"))) return;
        if (Started<0) Started=Now();
        const float Elapsed=Now()-Started;
        if (!Check(Elapsed<60,TEXT("step timeout"))) return;
        if (Steps[Cursor].Run(Elapsed))
        {
            ++Cursor;
            Started=-1;
        }
        if (!Leaving && !Failed)
            PC()->GetWorldTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(PC(),[](){ Tick(); }));
    }

#include "UpgradeAPlaytest.inl"
#include "UpgradeBPlaytest.inl"
#include "UpgradeCPlaytest.inl"
#include "DemolitionTrailer.inl"

    static void Start(UWorld* World)
    {
        Controller=Cast<FPC>(World->GetFirstPlayerController());
        if (!Check(PC() && PC()->Save && PC()->Bank && PC()->Worker && PC()->Site && !PC()->Save->bPreview &&
            PC()->Save->SlotPrefix.StartsWith(TEXT("DS_Audit_")) && !IsRunningCommandlet() &&
            World->WorldType==EWorldType::Game && GDynamicRHI && !GUsingNullRHI,TEXT("isolated rendered standalone"))) return;
        if (!Check(World->GetGameViewport()->ViewModeIndex==VMI_Lit,TEXT("lit rendering after F5/F9 or travel"))) return;
        if (!Check(Account()->CurrentMap==Map() && World->GetMapName().EndsWith(UDemolitionCatalog::MapName(Map())) &&
            Site()->Roots.Num()==Count[Map()] && Site()->ContractValue==Value[Map()],TEXT("physical map and root counts"))) return;
        Steps.Reset();
        Cursor=0;
        Started=-1;
        Leaving=false;
        if (!Visit && !Restoring)
        {
            FinalRun=FParse::Param(FCommandLine::Get(),TEXT("UpgradeC"));
            Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/(FinalRun ? TEXT("UpgradeC") : TEXT("Phase5")));
            IFileManager::Get().MakeDirectory(*Folder,true);
            CareerId=Account()->RunId;
            UE_LOG(LogTemp,Display,TEXT("DS5_DEVICE engine=%s gpu=[%s] rhi=%s pid=%u slot=%s"),*FEngineVersion::Current().ToString(),
                *GRHIAdapterName,GDynamicRHI->GetName(),FPlatformProcess::GetCurrentProcessId(),*PC()->Save->SlotPrefix);
            if (!Check(!Account()->WalletGold && Account()->Entries.Num()==0 && Account()->OwnedMask==1 &&
                Tier()==1 && !Account()->SpawnPad && FVector::Dist2D(PC()->Worker->GetActorLocation(),FVector(-1100,0,0))<5,
                TEXT("clean BM plaza and fists"))) return;
        }
        if (!Check(Account()->RunId==CareerId && LastBalance==Account()->WalletGold &&
            (Visit==0 || Account()->OwnedMask==15),TEXT("travel wallet or ownership"))) return;
        Event(Restoring ? TEXT("reload") : TEXT("arrival"),FString::Printf(TEXT("roots=%d contract=%lld"),Site()->Roots.Num(),Site()->ContractValue));
        if (FinalRun && (Restoring || Visit)) CheckSettingsC();
        if (Restoring || Visit==3) CheckRestore();
        else
        {
            if (!Check(Site()->Earned==0,TEXT("independent clean contract"))) return;
            if (FinalRun) LiveC();
            else Live();
            Exhaustive();
        }
        Tick();
    }
}

void StartPhase5(UWorld* World)
{
    if (FParse::Param(FCommandLine::Get(),TEXT("DemolitionTrailer")))
    {
        if (World->WorldType==EWorldType::Game && !World->GetMapName().EndsWith(TEXT("Entry")))
        {
            FTimerHandle TrailerStart;
            World->GetTimerManager().SetTimer(TrailerStart,FTimerDelegate::CreateWeakLambda(World,[World](){ DS5::StartTrailer(World); }),1.2f,false);
        }
        return;
    }
    if ((FParse::Param(FCommandLine::Get(),TEXT("UpgradeB")) ||
         FParse::Param(FCommandLine::Get(),TEXT("UpgradeBWindow"))) && !World->GetMapName().EndsWith(TEXT("Entry")))
    {
        FTimerHandle Startup;
        World->GetTimerManager().SetTimer(Startup,FTimerDelegate::CreateWeakLambda(World,[World](){ DS5::StartBeauty(World); }),2.f,false);
        return;
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("UpgradeA")))
    {
        FTimerHandle Start;
        World->GetTimerManager().SetTimer(Start,FTimerDelegate::CreateWeakLambda(World,[World](){ DS5::StartUpgrade(World); }),1.3f,false);
        return;
    }
    if (!FParse::Param(FCommandLine::Get(),TEXT("DemolitionPhase5"))) return;
    FTimerHandle Handle;
    World->GetTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(World,[World](){ DS5::Start(World); }),.6f,false);
}
#endif
