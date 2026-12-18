#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Components/ActorComponent.h"
#include "DemolitionCatalog.h"
#include "DemolitionEconomy.generated.h"

USTRUCT(BlueprintType)
struct DEMOLITIONSIMULATOR_API FRootProgress
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) FName TypeId;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int32 LostHP = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int32 DamageBP = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int32 FractureBP = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TArray<uint8> ZoneStage;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TArray<int32> Weights;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int64 PaidGold = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int64 Revision = 0;
};

USTRUCT()
struct FPendingSupport
{
    GENERATED_BODY()
    UPROPERTY() FName Target;
    UPROPERTY() int32 Map = 0;
    UPROPERTY() int32 Damage = 0;
    UPROPERTY() double Remaining = 0;
};

UCLASS(BlueprintType)
class DEMOLITIONSIMULATOR_API UDemolitionSaveGame : public USaveGame
{
    GENERATED_BODY()
public:
    UPROPERTY() int32 SchemaVersion = 3;
    UPROPERTY() FGuid RunId;
    UPROPERTY() FString CatalogHash;
    UPROPERTY() int64 CommitSeq = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int64 WalletGold = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int32 OwnedMask = 1;
    UPROPERTY() int32 SelectedHandTool = 1;
    UPROPERTY() int32 CurrentMap = 0;
    UPROPERTY() int32 SpawnPad = 0;
    UPROPERTY() float MouseSensitivity = 1.f;
    UPROPERTY() uint8 VisualQuality = 0;
    UPROPERTY() bool bInvertY = false;
    UPROPERTY() float MasterVolume = 1.f;
    UPROPERTY() float DestructionVolume = 1.f;
    UPROPERTY() float VehicleVolume = .85f;
    UPROPERTY() TMap<FName,FRootProgress> Entries;
    UPROPERTY() TArray<FPendingSupport> Supports;
    bool Owns(int32 Tier) const { return Tier >= 1 && Tier <= 4 && (OwnedMask & (1 << (Tier-1))) != 0; }
    bool Validate(const UDemolitionCatalog& Catalog) const;
};

UCLASS()
class DEMOLITIONSIMULATOR_API UDemolitionSaveSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
    UPROPERTY(Transient, BlueprintReadOnly) TObjectPtr<UDemolitionCatalog> Catalog;
    UPROPERTY(Transient, BlueprintReadOnly) TObjectPtr<UDemolitionSaveGame> State;
    FString SlotPrefix;
    FString Status;
    bool bPreview = true;
    bool Open(const FString& Prefix, UDemolitionCatalog* Data);
    bool LoadLatest();
    bool SaveNow();
    FString MapPackage(int32 Index) const;
private:
    bool bReadOnly = false;
    int32 ActiveSlot = -1;
    UDemolitionSaveGame* ReadSlot(int32 Slot) const;
};

DECLARE_MULTICAST_DELEGATE_TwoParams(FDemolitionPayout, FName, int64);

UCLASS(ClassGroup=Demolition, meta=(BlueprintSpawnableComponent))
class DEMOLITIONSIMULATOR_API UDemolitionEconomyComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UPROPERTY(Transient, BlueprintReadOnly) TObjectPtr<UDemolitionSaveGame> Account;
    FDemolitionPayout OnPayout;
    static int64 TargetGold(int64 Gold, int32 D, int32 F);
    static int32 Fragmentation(const TArray<int32>& Weights, const TArray<uint8>& Stages);
    int64 ApplyProgress(FName Id, const FAssetSpec& Spec, int32 LostHP, const TArray<uint8>& Stages);
    const FRootProgress& Progress(FName Id) const;
    bool Purchase(int32 Tier);
    bool Select(int32 Tier);
};
