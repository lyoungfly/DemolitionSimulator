#include "DemolitionGameMode.h"
#include "DemolitionCharacter.h"
#include "DemolitionPlayerController.h"
#include "DemolitionWorldSubsystem.h"
#include "DemolitionEconomy.h"
#include "DestructibleAssetActor.h"
#include "GameFramework/PlayerStart.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Components/LightComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Kismet/GameplayStatics.h"

ADemolitionWorkPad::ADemolitionWorkPad()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("GroundAnchor")));
}

ADemolitionPassage::ADemolitionPassage()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Threshold")));
}

ADemolitionPlayerState::ADemolitionPlayerState()
{
    Economy = CreateDefaultSubobject<UDemolitionEconomyComponent>(TEXT("Economy"));
}

ADemolitionGameMode::ADemolitionGameMode()
{
    DefaultPawnClass = ADemolitionCharacter::StaticClass();
    PlayerControllerClass = ADemolitionPlayerController::StaticClass();
    PlayerStateClass = ADemolitionPlayerState::StaticClass();
}

void ADemolitionGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
    Super::InitGame(MapName,Options,ErrorMessage);
    auto* Save = GetGameInstance()->GetSubsystem<UDemolitionSaveSubsystem>();
    if (!Save || !Save->State) { ErrorMessage = TEXT("Demolition catalog is unavailable"); return; }
    if (MapName.EndsWith(TEXT("Entry")) && Save->bPreview) CreateTestYard(Save);
    for (int32 I = 0; I < 3; ++I)
        if (MapName.EndsWith(UDemolitionCatalog::MapName(I)) && Save->State->CurrentMap != I)
        {
            // An explicit launch map must not inherit another map's raised work pad.
            Save->State->CurrentMap = I;
            Save->State->SpawnPad = 0;
            ++Save->State->CommitSeq;
        }
}

void ADemolitionGameMode::StartPlay()
{
    // Keep the deck out of the first rendered frame, including before possession.
    // Only the controller may activate it when travelling to the elevated pad.
    const bool WhiteHouse = GetWorld()->GetMapName().EndsWith(TEXT("L_WhiteHouse"));
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag(TEXT("DS_ElevatedDeck")))
        {
            It->SetActorHiddenInGame(true);
            It->SetActorEnableCollision(false);
        }
        if (!WhiteHouse) continue;
        auto* Room=It->GetStaticMeshComponent();
        UStaticMesh* Mesh=Room->GetStaticMesh();
        if (!Mesh || !(Mesh->GetFName()=="SM_EastRoom" || Mesh->GetFName()=="SM_CrossHall" ||
                       Mesh->GetFName()=="SM_OvalRoom")) continue;
        // PA is also used by piano keys and exterior paint. Scope the offset to
        // the room shells. PL already has a matte ORM roughness of ~0.82.
        for (int32 Slot=0; Slot<Room->GetNumMaterials(); ++Slot)
        {
            auto* Paint=Room->GetMaterial(Slot);
            if (!Paint || Paint->GetFName()!="MI_PA") continue;
            if (auto* Plaster=Room->CreateDynamicMaterialInstance(Slot,Paint))
            {
                Plaster->SetScalarParameterValue(TEXT("RoughOffset"),.32f);
                UE_LOG(LogTemp,Display,TEXT("DS_PLASTER mesh=%s slot=%d source=MI_PA offset=%.3f"),
                    *Mesh->GetName(),Slot,Plaster->K2_GetScalarParameterValue(TEXT("RoughOffset")));
            }
        }
    }
    Super::StartPlay();
#if WITH_DEV_AUTOMATION_TESTS
    extern void StartDemolitionPlaytest(UWorld* World);
    StartDemolitionPlaytest(GetWorld());
    extern void StartFormalCheck(UWorld* World);
    StartFormalCheck(GetWorld());
    extern void StartPhase5(UWorld* World);
    StartPhase5(GetWorld());
#endif
    auto* Save = GetGameInstance()->GetSubsystem<UDemolitionSaveSubsystem>();
    if (Save && Save->State && !Save->bPreview && GetWorld()->GetMapName().EndsWith(TEXT("Entry")))
        UGameplayStatics::OpenLevel(this,FName(*Save->MapPackage(Save->State->CurrentMap)));
}

// Only the engine entry world gets this isolated, disposable set of training roots.
// Formal maps are always assembled by the editor bridge and have a separate save prefix.
void ADemolitionGameMode::CreateTestYard(UDemolitionSaveSubsystem* Save)
{
    UWorld* W = GetWorld();
    const int32 Map = Save->State->CurrentMap;
    const FString Code = UDemolitionCatalog::MapCode(Map);
    const TArray<TArray<FName>> Sets = {
        {"BM_16","BM_17","BM_07","BM_13","BM_14","BM_01","BM_04"},
        {"WH_10","WH_11","WH_13","WH_17","WH_14","WH_01","WH_02"},
        {"FC_25","FC_26","FC_12","FC_21","FC_22","FC_01","FC_04"}
    };
    const auto& Types = Sets[Map];
    auto* Cube = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    int32 Serial = 0;
    auto Root = [&](int32 Type, FVector At, FVector Size)
    {
        auto Spec = Save->Catalog->Modules.FindChecked(Types[Type]);
        Spec.Parts.Reset();
        Spec.Materials.Reset();
        FTransform T(FRotator::ZeroRotator,At,Size/100);
        UStaticMesh* Model = Cube;
        if (Spec.TypeId == "BM_16" && FPackageName::DoesPackageExist(TEXT("/Game/Demolition/Phase3/Case/SM_TestCase/SM_TestCase/StaticMeshes/SM_TestCase")))
        {
            auto ReadCase = [](FString Name)
            {
                const FString Path = FString::Printf(TEXT("/Game/Demolition/Phase3/Case/%s/%s/StaticMeshes/%s.%s"),*Name,*Name,*Name,*Name);
                return LoadObject<UStaticMesh>(nullptr,*Path);
            };
            Model = ReadCase(TEXT("SM_TestCase"));
            Spec.ZoneWeights = {2500,2500,2500,2500};
            for (int32 Z = 1; Z <= 4; ++Z) Spec.Parts.Add(ReadCase(FString::Printf(TEXT("SM_TestCase_Z%02d"),Z)));
            T = FTransform(FRotator(0,90,0),At-FVector(0,0,Size.Z*.5),FVector(1,1,Size.Z/128.));
        }
        auto* A = W->SpawnActorDeferred<ADestructibleAssetActor>(ADestructibleAssetActor::StaticClass(),T);
        const FString Id = FString::Printf(TEXT("%s.Practice.%s.%04d"),*Code,*Spec.TypeId.ToString(),++Serial);
        A->Configure(FName(*Id),Spec,Model,Model == Cube);
        A->FinishSpawning(T);
        return A;
    };
    const FLinearColor Accent = Map == 0 ? FLinearColor(.05f,.45f,.50f) :
        Map == 1 ? FLinearColor(.17f,.31f,.66f) : FLinearColor(.67f,.14f,.05f);
    auto Block = [&](FVector At, FVector Size, FLinearColor Color, bool Solid)
    {
        UDemolitionWorldSubsystem::Shape(W->SpawnActor<AActor>(),nullptr,"Cube",At,Size/100,Color,Solid);
    };
    for (int32 P = 0; P < 3; ++P)
    {
        const FVector Base(0,P*3400,P == 2 ? 900 : 0);
        Block(Base+FVector(180,0,-35),{3800,3000,70},{.116f,.15f,.175f},true);
        for (int32 Line = -6; Line <= 6; ++Line)
        {
            Block(Base+FVector(180,Line*200,.25),{3600,2,.4},{.21f,.26f,.28f},false);
            Block(Base+FVector(Line*200,0,.25),{2,2800,.4},{.21f,.26f,.28f},false);
        }
        for (int32 Side : {-1,1})
        {
            Block(Base+FVector(250,Side*1460.,50),{3550,28,100},Accent,true);
            Block(Base+FVector(0,Side*860.,.7),{2900,14,1},{.84f,.48f,.06f},false);
        }
        Block(Base+FVector(1700,0,180),{50,2900,360},Accent,true);
        Block(Base+FVector(1660,0,355),{30,2900,12},{.87f,.59f,.14f},false);
        if (P == 1)
        {
            Block(Base+FVector(200,0,740),{3000,2800,42},{.29f,.31f,.35f},true);
            for (int32 S : {-1,1}) Block(Base+FVector(200,S*1250.,350),{3000,48,700},Accent,true);
        }
        for (int32 V = 0; V < 2; ++V)
        {
            const FVector Pos = Base+(V ? FVector(-165,-455,0) : FVector::ZeroVector);
            auto* Pad = W->SpawnActor<ADemolitionWorkPad>(Pos,FRotator::ZeroRotator);
            Pad->Index = P;
            Pad->bVehicle = V != 0;
            if (V)
            {
                for (int32 S : {-1,1}) Block(Pos+FVector(0,S*171.,.8),{445,10,1},Accent,false);
            }
            else if (P == Save->State->SpawnPad) W->SpawnActor<APlayerStart>(Pos+FVector(0,0,94),FRotator::ZeroRotator);
        }
        // Repeated inexpensive targets allow a zero-balance start on each site.
        for (int32 I = 0; I < 6; ++I)
        {
            Root(I%2,Base+FVector(117,133.*I,93),{54,86,186});
            Root(1,Base+FVector(360,133.*I,76),{86,80,152});
        }
        for (int32 I = 0; I < 4; ++I) Root(2,Base+FVector(620,155.*I,116),{110,120,232});
        Root(3,Base+FVector(945,180,135),{136,180,270});
        Root(4,Base+FVector(945,475,115),{122,160,230});
        for (int32 I = 0; I < 3; ++I)
        {
            const FVector Column = Base+FVector(395+I*360,-455,0);
            auto* Lower = Root(5,Column+FVector(0,0,176),{115,125,352});
            auto* Upper = Root(6,Column+FVector(0,0,405),{192,173,106});
            Lower->SupportedDependents.Add(Upper);
            Lower->CollapseDamage = Upper->Spec.MaxHP;
        }
    }
    W->SpawnActor<ASkyAtmosphere>();
    auto* Sky = W->SpawnActor<ASkyLight>();
    auto* Ambient = Sky->GetLightComponent();
    Ambient->SetMobility(EComponentMobility::Movable);
    Ambient->SetLowerHemisphereColor(FLinearColor(.16f,.20f,.24f));
    Ambient->SetIntensity(1.4f);
    Ambient->SetRealTimeCaptureEnabled(true);
    auto* Sun = W->SpawnActor<ADirectionalLight>(FVector(0,0,1600),FRotator(-52,32,0));
    CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent())->SetAtmosphereSunLight(true);
    CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent())->SetForwardShadingPriority(2);
    Sun->GetLightComponent()->SetMobility(EComponentMobility::Movable);
    Sun->GetLightComponent()->SetIntensity(3.4f);
    auto* Fill = W->SpawnActor<ADirectionalLight>(FVector(0,0,1600),FRotator(-22,-146,0));
    Fill->GetLightComponent()->SetMobility(EComponentMobility::Movable);
    Fill->GetLightComponent()->SetCastShadows(false);
    Fill->GetLightComponent()->SetIntensity(1.15f);
    UE_LOG(LogTemp,Display,TEXT("DS_YARD map=%s roots=%d pads=3 vehiclePads=3"),*Code,Serial);
}
