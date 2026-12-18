#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/DataTable.h"
#include "DemolitionCatalog.generated.h"

class UGeometryCollection;
class UStaticMesh;
class UMaterialInterface;

USTRUCT(BlueprintType)
struct DEMOLITIONSIMULATOR_API FAssetSpec : public FTableRowBase
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FName TypeId;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FString Label;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FString Dimensions;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FString Note;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 Count = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 MaxHP = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int32 MinTier = 1;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) int64 ValueGold = 0;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FName Profile;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<FName> MaterialSlots;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<TSoftObjectPtr<UMaterialInterface>> Materials;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<int32> ZoneWeights;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TSoftObjectPtr<UStaticMesh> IntactMesh;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TSoftObjectPtr<UGeometryCollection> Collection;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<TSoftObjectPtr<UStaticMesh>> Parts;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<FTransform> PartTransforms;
    bool IsValidSpec() const;
    FString MaterialName() const;
    FLinearColor Tint() const;
};

USTRUCT(BlueprintType)
struct DEMOLITIONSIMULATOR_API FEquipmentSpec : public FTableRowBase
{
    GENERATED_BODY()
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) FName ToolId;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) FString Label;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int32 Tier = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int64 PriceGold = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int32 BaseDamage = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float ReachCm = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float RadiusCm = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float ImpulseKgCmPerS = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float CooldownS = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) int32 MaxTargets = 1;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float HeavyMultiplier = 1;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) FName SweepMode;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) FName Animation;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TSoftObjectPtr<UStaticMesh> Mesh;
};

UCLASS(BlueprintType)
class DEMOLITIONSIMULATOR_API UDemolitionCatalog : public UPrimaryDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) FString Version;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) FString SourceHash;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TMap<FName,FAssetSpec> Modules;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TMap<FName,FAssetSpec> Prototypes;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TMap<FName,TSoftObjectPtr<UMaterialInterface>> Surfaces;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TArray<FEquipmentSpec> Equipment;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) TMap<FName,TSoftObjectPtr<UStaticMesh>> VehicleMeshes;

    static FString SourceFile();
    static UDemolitionCatalog* LoadCatalog(UObject* Owner);
    bool ReadJson(const FString& File);
    static const FEquipmentSpec& Tool(int32 Tier);
    static FString Money(int64 Gold);
    static FString MapName(int32 Index);
    static FString MapCode(int32 Index);
    static FString MapLabel(int32 Index);
    static FString PadLabel(int32 Index, int32 Map = -1);
};
