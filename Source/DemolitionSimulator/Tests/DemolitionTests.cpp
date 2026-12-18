#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "DemolitionCatalog.h"
#include "DemolitionAudioSubsystem.h"
#include "DemolitionPlayerController.h"
#include "DemolitionCharacter.h"
#include "Components/BoxComponent.h"
#include "DemolitionEconomy.h"
#include "DemolitionWorldSubsystem.h"
#include "DemolitionExcavatorPawn.h"
#include "DestructibleAssetActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"

namespace DemolitionTests
{
    constexpr auto Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;
    using BankType = UDemolitionEconomyComponent;

    UDemolitionCatalog* Catalog()
    {
        auto* Data = NewObject<UDemolitionCatalog>();
        return Data->ReadJson(UDemolitionCatalog::SourceFile()) ? Data : nullptr;
    }

    BankType* Bank()
    {
        auto* Result = NewObject<BankType>();
        Result->Account = NewObject<UDemolitionSaveGame>();
        return Result;
    }

    struct FScene
    {
        UWorld* World = UWorld::CreateWorld(EWorldType::Game,false);
        UDemolitionWorldSubsystem* Site = World->GetSubsystem<UDemolitionWorldSubsystem>();
        BankType* Ledger = Bank();
        FScene()
        {
            Ledger->Account->OwnedMask = 15;
            Site->Bind(Ledger);
        }
        ~FScene() { World->DestroyWorld(false); }
        ADestructibleAssetActor* Spawn(FName Id, const FAssetSpec& Spec, double X)
        {
            auto* Root = World->SpawnActor<ADestructibleAssetActor>(FVector(X,0,100),FRotator::ZeroRotator);
            Root->Configure(Id,Spec,LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")),true);
            Site->RegisterRoot(Root);
            return Root;
        }
    };
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionLedgerTest,"Demolition.Economy.BM13",DemolitionTests::Flags)
bool FDemolitionLedgerTest::RunTest(const FString&)
{
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Load catalog"),Data)) return false;
    auto* Bank = DemolitionTests::Bank();
    auto Spec = Data->Modules.FindChecked("BM_13");
    Spec.ZoneWeights = {2500,2500,2500,2500};
    const FName Key("BM.Exhibit.BM_13.0001");
    const int32 Loss[] = {0,550,1100,1100,1100,1100};
    const TArray<TArray<uint8>> Stages = {{0,0,0,0},{0,0,0,0},{1,1,1,1},{2,2,1,1},{2,2,1,1},{2,2,2,2}};
    const int64 Expected[] = {0,1950,4550,4875,4875,5200};
    const int64 Changes[] = {0,1950,2600,325,0,325};
    for (int32 I = 0; I < 6; ++I)
    {
        const int64 Delta = Bank->ApplyProgress(Key,Spec,Loss[I],Stages[I]);
        TestEqual(TEXT("Cumulative G"),Bank->Account->WalletGold,Expected[I]);
        TestEqual(TEXT("Delta G"),Delta,Changes[I]);
        AddInfo(FString::Printf(TEXT("BM_13 event=%d total=%lld delta=%lld"),I,Bank->Account->WalletGold,Delta));
    }
    TestEqual(TEXT("Stale event"),Bank->ApplyProgress(Key,Spec,550,Stages[1]),int64(0));
    TestEqual(TEXT("Invalid stage"),Bank->ApplyProgress(Key,Spec,1100,{3,0,0,0}),int64(0));
    TestEqual(TEXT("Overflow refused"),UDemolitionEconomyComponent::TargetGold(MAX_int64,10000,10000),int64(0));
    TestEqual(TEXT("No damage no grant"),UDemolitionEconomyComponent::TargetGold(5200,0,10000),int64(0));
    TestEqual(TEXT("Display dollars"),UDemolitionCatalog::Money(5200),FString(TEXT("$52,000")));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionCatalogTest,"Demolition.Economy.AllCatalogWeights",DemolitionTests::Flags)
bool FDemolitionCatalogTest::RunTest(const FString&)
{
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Source data"),Data)) return false;
    TestEqual(TEXT("Source types"),Data->Modules.Num(),70);
    TestTrue(TEXT("Measured uneven zone weights"),Data->Modules.FindChecked("BM_13").ZoneWeights == TArray<int32>({1139,2787,2919,3155}));
    auto* Bank = DemolitionTests::Bank();
    int32 Instances = 0;
    for (const auto& Pair : Data->Modules)
    {
        const auto& Spec = Pair.Value;
        TArray<uint8> Coarse,Fine;
        Coarse.Init(1,Spec.ZoneWeights.Num());
        Fine.Init(2,Spec.ZoneWeights.Num());
        for (int32 I = 0; I < Spec.Count; ++I)
        {
            const FName Id(*(Pair.Key.ToString()+TEXT(".")+LexToString(I)));
            Bank->ApplyProgress(Id,Spec,Spec.MaxHP,Coarse);
            TestEqual(TEXT("Half fracture"),Bank->Progress(Id).FractureBP,5000);
            Bank->ApplyProgress(Id,Spec,Spec.MaxHP,Fine);
            TestEqual(TEXT("Ceiling"),Bank->Progress(Id).PaidGold,Spec.ValueGold);
            TestEqual(TEXT("Repeat"),Bank->ApplyProgress(Id,Spec,Spec.MaxHP,Fine),int64(0));
            ++Instances;
        }
    }
    TestEqual(TEXT("All priced roots"),Instances,1052);
    TestEqual(TEXT("Exact total"),Bank->Account->WalletGold,int64(193814));
    AddInfo(FString::Printf(TEXT("%d types, %d roots, %lld G"),Data->Modules.Num(),Instances,Bank->Account->WalletGold));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionToolsTest,"Demolition.Equipment.GatesAndPurchase",DemolitionTests::Flags)
bool FDemolitionToolsTest::RunTest(const FString&)
{
    auto* Bank = DemolitionTests::Bank();
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Gear source"),Data)) return false;
    TestTrue(TEXT("Free fist"),Bank->Account->Owns(1));
    TestFalse(TEXT("Skip tier"),Bank->Purchase(3));
    const int32 Price[] = {0,60,600,6000}, Damage[] = {12,60,180,850}, Range[] = {190,240,290,750}, Radius[] = {28,42,60,180};
    const float Cooldown[] = {.30f,.54f,.86f,1.50f};
    for (int32 T = 1; T <= 4; ++T)
    {
        const auto& Tool = Data->Equipment[T-1];
        TestEqual(TEXT("Tier"),Tool.Tier,T);
        TestEqual(TEXT("Gold"),Tool.PriceGold,int64(Price[T-1]));
        TestEqual(TEXT("Power"),Tool.BaseDamage,Damage[T-1]);
        TestEqual(TEXT("Reach"),Tool.ReachCm,float(Range[T-1]));
        TestEqual(TEXT("Radius"),Tool.RadiusCm,float(Radius[T-1]));
        TestEqual(TEXT("Cooldown"),Tool.CooldownS,Cooldown[T-1]);
        for (const auto& Pair : Data->Modules)
            TestEqual(TEXT("Penetration matrix"),ADestructibleAssetActor::Penetrates(T,Pair.Value),T >= Pair.Value.MinTier);
        if (T == 1) continue;
        Bank->Account->WalletGold = Tool.PriceGold-1;
        TestFalse(TEXT("One G short"),Bank->Purchase(T));
        ++Bank->Account->WalletGold;
        TestTrue(TEXT("Exact purchase"),Bank->Purchase(T));
        TestFalse(TEXT("Double click"),Bank->Purchase(T));
        TestEqual(TEXT("One debit"),Bank->Account->WalletGold,int64(0));
    }
    TestTrue(TEXT("Re-equip fist"),Bank->Select(1));
    TestFalse(TEXT("No vehicle in hand"),Bank->Select(4));
    TestEqual(TEXT("Charged damage"),FMath::RoundToInt(180*Data->Equipment[2].HeavyMultiplier),324);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionCollapseTest,"Demolition.Structure.CascadeOnce",DemolitionTests::Flags)
bool FDemolitionCollapseTest::RunTest(const FString&)
{
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Data"),Data)) return false;
    DemolitionTests::FScene Scene;
    const auto& Spec = Data->Modules.FindChecked("BM_16");
    auto* Lower = Scene.Spawn("BM.Test.Low",Spec,0);
    auto* Middle = Scene.Spawn("BM.Test.Middle",Spec,250);
    auto* Upper = Scene.Spawn("BM.Test.Top",Data->Modules.FindChecked("BM_13"),500);
    Lower->SupportedDependents = {Middle,Middle};
    Middle->SupportedDependents = {Lower,Upper,Upper};
    Middle->CollapseDamage = 165;
    const FVector V = FVector::ForwardVector;
    TestFalse(TEXT("Mallet blocked by stone"),Upper->Impact(2,60,Upper->GetActorLocation(),V,0));
    TestEqual(TEXT("Zero blocked damage"),Scene.Ledger->Progress(Upper->StableId).LostHP,0);
    TestEqual(TEXT("Zero blocked reward"),Scene.Ledger->Account->WalletGold,int64(0));
    Lower->Impact(1,12,Lower->GetActorLocation(),V,0);
    TestEqual(TEXT("No early chain"),Scene.Ledger->Progress(Middle->StableId).LostHP,0);
    Lower->Impact(1,12,Lower->GetActorLocation(),V,0);
    for (int32 I=0; I<30; ++I) Scene.Site->AdvanceSupports(.01f);
    TestEqual(TEXT("Second link dies"),Scene.Ledger->Progress(Middle->StableId).DamageBP,10000);
    TestEqual(TEXT("Duplicate edges ignored"),Scene.Ledger->Progress(Upper->StableId).LostHP,165);
    TestTrue(TEXT("Combo recorded"),Scene.Site->Combo >= 3);
    TestEqual(TEXT("Only the middle support broke"),Scene.Site->StructuralBreaks,1);
    TestEqual(TEXT("Support share already in ledger"),Scene.Site->StructuralGold,
        Scene.Ledger->Progress(Middle->StableId).PaidGold+Scene.Ledger->Progress(Upper->StableId).PaidGold);
    for (UStaticMeshComponent* Part : Lower->Chunks)
        Lower->Impact(1,12,Part->GetComponentLocation(),V,0,Part);
    TestEqual(TEXT("Cleanup does not re-collapse"),Scene.Ledger->Progress(Upper->StableId).LostHP,165);
    TestEqual(TEXT("All fine"),Scene.Ledger->Progress(Lower->StableId).PaidGold,Spec.ValueGold);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionSweepTest,"Demolition.Structure.SweepStages",DemolitionTests::Flags)
bool FDemolitionSweepTest::RunTest(const FString&)
{
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Source"),Data)) return false;
    DemolitionTests::FScene Scene;
    const auto& Spec = Data->Modules.FindChecked("BM_13");
    auto* Target = Scene.Spawn("BM.Test.Stone",Spec,180);
    auto* User = Scene.World->SpawnActor<AActor>();
    FDemolitionSwing Swing;
    Swing.Reset(3,false);
    for (int32 I=0; I<3; ++I) Scene.Site->Sweep(User,{0,0,100},{180,0,100},Swing);
    TestEqual(TEXT("Three samples one hit"),Scene.Ledger->Progress(Target->StableId).LostHP,180);
    for (int32 I=0; I<3; ++I) Target->Impact(3,180,{180,0,100},FVector::ForwardVector,0);
    TestEqual(TEXT("65% promotes all visible sections"),Target->Chunks.Num(),Spec.ZoneWeights.Num());
    TestEqual(TEXT("One loose section at 65%"),Scene.Ledger->Progress(Target->StableId).ZoneStage.FilterByPredicate([](uint8 S){ return S==1; }).Num(),1);
    for (int32 I=0; I<3; ++I) Target->Impact(3,180,{180,0,100},FVector::ForwardVector,0);
    TestEqual(TEXT("Seven swings"),Scene.Ledger->Progress(Target->StableId).PaidGold,int64(4550));
    if (!Target->Chunks.Num()) return false;
    auto* Part = Target->Chunks[0].Get();
    Target->Impact(3,180,Part->GetComponentLocation(),FVector::UpVector,0,Part);
    const int64 After = Scene.Ledger->Account->WalletGold;
    TestFalse(TEXT("Retired component is ignored"),Target->Impact(3,180,Part->GetComponentLocation(),FVector::UpVector,0,Part));
    TestEqual(TEXT("No duplicate component pay"),Scene.Ledger->Account->WalletGold,After);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionStorageTest,"Demolition.Save.CrossMapNoReplay",DemolitionTests::Flags)
bool FDemolitionStorageTest::RunTest(const FString&)
{
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Source"),Data)) return false;
    const FString Prefix = TEXT("DS_Automation_")+FGuid::NewGuid().ToString();
    auto NewSession = [&]()
    {
        auto* S = NewObject<UDemolitionSaveSubsystem>(NewObject<UGameInstance>());
        S->Open(Prefix,Data);
        return S;
    };
    auto* S = NewSession();
    auto* Bank = DemolitionTests::Bank();
    Bank->Account = S->State;
    const auto& Stone = Data->Modules.FindChecked("BM_13");
    const auto& Window = Data->Modules.FindChecked("WH_10");
    const auto& Lamp = Data->Modules.FindChecked("FC_25");
    auto Credit = [&](FName Id,const FAssetSpec& Spec,uint8 Stage)
    {
        TArray<uint8> Zones;
        Zones.Init(Stage,Spec.ZoneWeights.Num());
        return Bank->ApplyProgress(Id,Spec,Spec.MaxHP,Zones);
    };
    Credit("BM.Exhibit.BM_13.0001",Stone,1);
    TestTrue(TEXT("Unlock mallet"),Bank->Purchase(2));
    S->State->CurrentMap = 1;
    TestTrue(TEXT("Save before travel"),S->SaveNow());
    S = NewSession();
    Bank->Account = S->State;
    TestEqual(TEXT("Previous map balance"),S->State->WalletGold,int64(4490));
    TestTrue(TEXT("Purchased item persisted"),S->State->Owns(2));
    Credit("WH.Hall.WH_10.0001",Window,2);
    S->State->CurrentMap = 2;
    TestTrue(TEXT("Save second map"),S->SaveNow());
    S = NewSession();
    Bank->Account = S->State;
    Credit("FC.Hall.FC_25.0001",Lamp,2);
    S->State->CurrentMap = 0;
    TestTrue(TEXT("Save third map"),S->SaveNow());
    S = NewSession();
    Bank->Account = S->State;
    TestEqual(TEXT("Three separate roots"),S->State->Entries.Num(),3);
    TestEqual(TEXT("Re-enter map"),Credit("BM.Exhibit.BM_13.0001",Stone,1),int64(0));
    TestEqual(TEXT("Remaining fracture only"),Credit("BM.Exhibit.BM_13.0001",Stone,2),int64(650));
    TestEqual(TEXT("Replay final"),Credit("BM.Exhibit.BM_13.0001",Stone,2),int64(0));
    TestEqual(TEXT("Global balance"),S->State->WalletGold,int64(5190));
    TestTrue(TEXT("Final save"),S->SaveNow());
    TestTrue(TEXT("Simulate interrupted write"),UGameplayStatics::SaveDataToSlot({1,2,3,4,5,6,7,8},Prefix+TEXT("1"),0));
    S = NewSession();
    TestEqual(TEXT("CRC rollback to slot zero"),S->State->WalletGold,int64(4540));
    TestEqual(TEXT("Restore last map"),S->State->CurrentMap,0);
    for (int32 I = 0; I < 2; ++I) UGameplayStatics::DeleteGameInSlot(Prefix+LexToString(I),0);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionRoutesTest,"Demolition.Equipment.ThreeZeroBalanceRoutes",DemolitionTests::Flags)
bool FDemolitionRoutesTest::RunTest(const FString&)
{
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Source"),Data)) return false;
    for (int32 Map = 0; Map < 3; ++Map)
    {
        auto* Bank = DemolitionTests::Bank();
        int32 Serial = 0;
        auto Destroy = [&](FName Type,int32 Count)
        {
            const auto& Row = Data->Modules.FindChecked(Type);
            TestTrue(TEXT("Prerequisite owned"),Bank->Account->Owns(Row.MinTier));
            TestTrue(TEXT("Count in catalog"),Count <= Row.Count);
            TArray<uint8> Fine;
            Fine.Init(2,Row.ZoneWeights.Num());
            for (int32 I=0; I<Count; ++I)
                Bank->ApplyProgress(FName(*(Type.ToString()+TEXT(".")+LexToString(++Serial))),Row,Row.MaxHP,Fine);
        };
        if (Map == 0) { Destroy("BM_21",8); Destroy("BM_16",12); Destroy("BM_17",12); }
        if (Map == 1) { Destroy("WH_10",8); Destroy("WH_19",12); Destroy("WH_16",3); }
        if (Map == 2) { Destroy("FC_25",8); Destroy("FC_26",4); }
        TestTrue(TEXT("Mallet"),Bank->Purchase(2));
        if (Map == 2) Destroy("FC_12",3);
        TestTrue(TEXT("Sledge"),Bank->Purchase(3));
        if (Map == 0) { Destroy("BM_12",1); Destroy("BM_13",1); Destroy("BM_15",1); }
        if (Map == 1) { Destroy("WH_17",1); Destroy("WH_13",2); Destroy("WH_14",1); }
        if (Map == 2) Destroy("FC_21",1);
        TestTrue(TEXT("Excavator"),Bank->Purchase(4));
        const int64 Expected[] = {110,670,800};
        TestEqual(TEXT("Cash after all purchases"),Bank->Account->WalletGold,Expected[Map]);
        AddInfo(FString::Printf(TEXT("%s balance=%lld G"),*UDemolitionCatalog::MapCode(Map),Bank->Account->WalletGold));
    }
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FDemolitionPartsTest,"Demolition.Structure.ImportedClosedParts",DemolitionTests::Flags)
bool FDemolitionPartsTest::RunTest(const FString&)
{
    auto* Data = DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("Source"),Data)) return false;
    auto Load = [](FString Name)
    {
        const FString Path = FString::Printf(TEXT("/Game/Demolition/Phase3/Case/%s/%s/StaticMeshes/%s.%s"),*Name,*Name,*Name,*Name);
        return LoadObject<UStaticMesh>(nullptr,*Path);
    };
    auto* Intact = Load(TEXT("SM_TestCase"));
    if (!TestNotNull(TEXT("Interchange intact"),Intact)) return false;
    auto Spec = Data->Modules.FindChecked("BM_16");
    Spec.ZoneWeights = {2500,2500,2500,2500};
    for (int32 I = 1; I <= 4; ++I)
    {
        auto* Mesh = Load(FString::Printf(TEXT("SM_TestCase_Z%02d"),I));
        if (!TestNotNull(TEXT("Interchange zone"),Mesh)) return false;
        Spec.Parts.Add(Mesh);
    }
    DemolitionTests::FScene Scene;
    auto* Root = Scene.World->SpawnActor<ADestructibleAssetActor>(FVector(0,0,100),FRotator::ZeroRotator);
    Root->Configure("BM.Calibration.BM_16.0001",Spec,Intact);
    Scene.Site->RegisterRoot(Root);
    const FVector Point(0,0,135);
    TestTrue(TEXT("First hit"),Root->Impact(1,12,Point,FVector::ForwardVector,600));
    TestTrue(TEXT("Still intact"),Root->IntactMesh->IsVisible());
    TestTrue(TEXT("Second hit"),Root->Impact(1,12,Point,FVector::ForwardVector,600));
    TestFalse(TEXT("Intact retired"),Root->IntactMesh->IsVisible());
    if (!TestEqual(TEXT("Real rigid bodies"),Root->Chunks.Num(),4)) return false;
    for (int32 I = 0; I < 4; ++I)
    {
        auto* Part = Root->Chunks[I].Get();
        TestTrue(TEXT("Actual Z mesh"),Part->GetStaticMesh() == Spec.Parts[I].Get());
        TestTrue(TEXT("Simulating"),Part->IsSimulatingPhysics());
        TestTrue(TEXT("Speed <= 1200"),Part->GetPhysicsLinearVelocity().Size() <= 1200.1);
        TestEqual(TEXT("Queryable"),Part->GetCollisionResponseToChannel(DemolitionTrace),ECR_Block);
        Root->Impact(1,12,Part->Bounds.Origin,FVector::ForwardVector,600,Part);
        TestFalse(TEXT("Fine stage retires zone"),Part->IsVisible());
    }
    TestEqual(TEXT("Full case reward"),Scene.Ledger->Account->WalletGold,Spec.ValueGold);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FUpgradeInput,"Demolition.UpgradeA.LookAndBuffers",DemolitionTests::Flags)
bool FUpgradeInput::RunTest(const FString&)
{
    const double Full=800*17.5/2.54;
    auto D=ADemolitionPlayerController::LookDegrees({Full,Full},1,false);
    TestTrue(TEXT("800 DPI horizontal and vertical 17.5 cm"),D.Equals({360,360},.001));
    D=ADemolitionPlayerController::LookDegrees({Full,Full},4,true);
    TestTrue(TEXT("inversion and upper clamp"),D.Equals({1080,-1080},.001));
    D=ADemolitionPlayerController::LookDegrees({Full,0},0,false);
    TestTrue(TEXT("lower bound"),D.Equals({72,0},.001));
    for (double V : {ADemolitionCharacter::JumpGrace,ADemolitionCharacter::AttackGrace})
    {
        FDemolitionInputWindow Input;
        Input.Arm(3,V);
        TestTrue(TEXT("buffer inside window"),Input.Take(3+V-.001));
        TestFalse(TEXT("one use per press"),Input.Take(3+V));
        Input.Arm(3,V);
        TestFalse(TEXT("expired input"),Input.Take(3+V+.001));
    }
    auto* Catalog=UDemolitionCatalog::LoadCatalog(GetTransientPackage());
    if (!TestNotNull(TEXT("baked content"),Catalog)) return false;
    const FString Prefix=TEXT("DS_Automation_")+FGuid::NewGuid().ToString();
    auto* Save=NewObject<UDemolitionSaveSubsystem>(NewObject<UGameInstance>());
    Save->Open(Prefix,Catalog);
    Save->State->MouseSensitivity=2.35f;
    Save->State->VisualQuality=2;
    Save->State->bInvertY=true;
    Save->State->MasterVolume=.77f;
    Save->State->DestructionVolume=.62f;
    Save->State->VehicleVolume=.41f;
    TestTrue(TEXT("round trip settings"),Save->SaveNow() && Save->LoadLatest());
    TestTrue(TEXT("six settings persisted"),Save->State->VisualQuality==2 && Save->State->MouseSensitivity==2.35f && Save->State->bInvertY &&
        Save->State->MasterVolume==.77f && Save->State->DestructionVolume==.62f && Save->State->VehicleVolume==.41f);
    for (int32 I=0; I<2; ++I) UGameplayStatics::DeleteGameInSlot(Prefix+LexToString(I),0);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FUpgradeTracks,"Demolition.UpgradeA.EdgePivotAndReverse",DemolitionTests::Flags)
bool FUpgradeTracks::RunTest(const FString&)
{
    DemolitionTests::FScene Scene;
    auto* Pad=Scene.World->SpawnActor<AActor>();
    UDemolitionWorldSubsystem::Shape(Pad,nullptr,"Cube",{-500,0,-50},{10,12,1},FLinearColor::White,true);
    auto* M=Scene.World->SpawnActor<ADemolitionExcavatorPawn>(FVector(-1,0,56),FRotator::ZeroRotator);
    if (!TestNotNull(TEXT("edge pawn"),M)) return false;
    auto* T=M->Tracks.Get();
    T->Throttle=1;
    T->Turn=1;
    T->StepTracks(.1f);
    TestTrue(TEXT("no translation off ledge"),M->GetActorLocation().X<0);
    TestTrue(TEXT("blocked forward preserves 58 degrees/sec yaw"),FMath::IsNearlyEqual(M->GetActorRotation().Yaw,5.8,.02));
    T->Turn=0;
    T->Throttle=-1;
    T->StepTracks(.1f);
    TestTrue(TEXT("reverse escape"),M->GetActorLocation().X<-6 && T->Speed<0);
    M->SetActorLocation({90,0,56},false,nullptr,ETeleportType::TeleportPhysics);
    T->Turn=-1;
    T->Throttle=0;
    T->StepTracks(.1f);
    TestTrue(TEXT("even without centre ground yaw is available"),FMath::Abs(M->GetActorRotation().Yaw)<.03);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FUpgradeDomino,"Demolition.UpgradeA.WaveBudget",DemolitionTests::Flags)
bool FUpgradeDomino::RunTest(const FString&)
{
    DemolitionTests::FScene Scene;
    auto* Data=DemolitionTests::Catalog();
    if (!TestNotNull(TEXT("specs"),Data)) return false;
    const auto& Spec=Data->Modules.FindChecked("BM_16");
    auto* Base=Scene.Spawn("Root",Spec,0);
    for (int32 I=1; I<=56; ++I)
        Base->SupportedDependents.Add(Scene.Spawn(FName(*LexToString(I)),Spec,120*I));
    Base->Impact(1,24,{},FVector::UpVector,0);
    auto& Queue=Scene.Ledger->Account->Supports;
    TestEqual(TEXT("all edges pending"),Queue.Num(),56);
    Scene.Site->AdvanceSupports(.049f);
    TestEqual(TEXT("first wave cannot start early"),Scene.Site->StructuralBreaks,0);
    for (int32 K=0; K<350 && Queue.Num(); ++K)
    {
        const int32 Old=Scene.Site->StructuralBreaks;
        Scene.Site->AdvanceSupports(.01f);
        TestTrue(TEXT("per tick cap"),Scene.Site->StructuralBreaks-Old<=UDemolitionWorldSubsystem::MaxRoots);
    }
    TestEqual(TEXT("all supports counted once"),Scene.Site->StructuralBreaks,56);
    TestTrue(TEXT("staggered"),Scene.Site->WaveTicks>=19 && Queue.IsEmpty());
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FUpgradeAudio,"Demolition.UpgradeA.AudioBankAndHooks",DemolitionTests::Flags)
bool FUpgradeAudio::RunTest(const FString&)
{
    DemolitionTests::FScene Scene;
    auto* Audio=Scene.World->GetSubsystem<UDemolitionAudioSubsystem>();
    Audio->LoadBank();
    TestEqual(TEXT("all USoundWave packages"),Audio->Loaded(),119);
    for (const TCHAR* Mat : {TEXT("G"),TEXT("C"),TEXT("W"),TEXT("S"),TEXT("H"),TEXT("M")})
        for (const TCHAR* Group : {TEXT("Hit"),TEXT("Break"),TEXT("Crush")})
            TestEqual(TEXT("variants"),Audio->Variants(FName(*FString::Printf(TEXT("%s_%s"),Group,Mat))),Group[0]=='C' ? 3 : 4);
    auto* Data=DemolitionTests::Catalog();
    auto* R=Scene.Spawn("Pane",Data->Modules.FindChecked("BM_16"),240);
    auto* User=Scene.World->SpawnActor<AActor>();
    FHitResult Contact;
    TestTrue(TEXT("190 cm included"),Scene.Site->AimHand(User,{.1,0,100},FVector::ForwardVector,1,Contact));
    TestFalse(TEXT("191 cm excluded"),Scene.Site->AimHand(User,{-1,0,100},FVector::ForwardVector,1,Contact));
    for (int32 I=0; I<2; ++I) R->Impact(1,12,R->GetActorLocation(),FVector::ForwardVector,0);
    R->Impact(1,12,R->GetActorLocation(),FVector::ForwardVector,0,R->Chunks[0]);
    for (FName Key : {FName("Hit"),FName("Break"),FName("Crush"),FName("Cash")})
        TestTrue(TEXT("game dispatch independent of null audio backend"),Audio->Requested.FindRef(Key)>0);
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FUpgradeRamps,"Demolition.UpgradeA.RampAndStep",DemolitionTests::Flags)
bool FUpgradeRamps::RunTest(const FString&)
{
    for (int32 Mode : {0,1})
    {
        DemolitionTests::FScene Scene;
        auto Box=[&](FVector P,FVector Size,FRotator R)
        {
            auto* Floor=Scene.World->SpawnActor<AActor>();
            auto* Shape=UDemolitionWorldSubsystem::Shape(Floor,nullptr,"Cube",P,Size/100,FLinearColor::White,true);
            Shape->SetWorldRotation(R);
        };
        Box({-500,0,-50},{1000,1200,100},FRotator::ZeroRotator);
        FRotator Slope(42,0,0);
        if (Mode==0) Box(Slope.RotateVector({750,0,-25}),{1500,1200,50},Slope);
        else Box({750,0,1},{1500,1200,102},FRotator::ZeroRotator);
        auto* M=Scene.World->SpawnActor<ADemolitionExcavatorPawn>(FVector(-300,0,56),FRotator::ZeroRotator);
        if (!TestNotNull(TEXT("track fixture"),M)) return false;
        auto* T=M->Tracks.Get();
        T->Throttle=1;
        for (int32 I=0; I<115; ++I) T->StepTracks(.016f);
        const FVector Top=M->Chassis->GetComponentLocation();
        AddInfo(FString::Printf(TEXT("mode=%d top=%s"),Mode,*Top.ToString()));
        TestTrue(TEXT("climbed without blocking"),Top.X>320 && Top.Z>(Mode==0 ? 270 : 50));
        T->Throttle=-1;
        for (int32 I=0; I<116; ++I) T->StepTracks(.016f);
        TestTrue(TEXT("reverse down without lock"),M->GetActorLocation().X<-250 && M->GetActorLocation().Z<60);
    }
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FUpgradeHighReach,"Demolition.UpgradeA.ElevatedToothContact",DemolitionTests::Flags)
bool FUpgradeHighReach::RunTest(const FString&)
{
    DemolitionTests::FScene Scene;
    auto* M=Scene.World->SpawnActor<ADemolitionExcavatorPawn>(FVector(-60,175,56),FRotator(0,73,0));
    if (!TestNotNull(TEXT("aim fixture"),M)) return false;
    for (double Grade : {0.,26.,-18.,42.})
    {
        M->Chassis->SetRelativeRotation(FRotator(Grade,0,0));
        const FTransform Frame=M->Chassis->GetComponentTransform();
        const FVector Eave=Frame.TransformPosition({435,218,627});
        TestTrue(TEXT("roof contact inside envelope"),M->Shortfall(Eave)<.01f);
        TestTrue(TEXT("farther eave shows range gap"),M->Shortfall(Frame.TransformPosition({850,218,627}))>120);
        M->Solve(Eave);
        M->CabYaw=M->AimYaw;
        M->BoomPitch=M->AimBoom;
        M->StickPitch=M->AimStick;
        M->BucketPitch=M->AimBucket;
        M->Pose();
        const double Error=FVector::Distance(Eave,M->Tooth(1));
        AddInfo(FString::Printf(TEXT("pitch=%.1f, centre tooth error=%.5f cm"),Grade,Error));
        TestTrue(TEXT("centre tooth reaches elevated off-axis target"),Error<.1);
    }
    return true;
}
#endif
