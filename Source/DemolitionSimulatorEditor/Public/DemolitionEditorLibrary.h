#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "DemolitionCatalog.h"
#include "DemolitionEditorLibrary.generated.h"

class ADestructibleAssetActor;
class ADemolitionWorkPad;
class APlayerStart;
class AStaticMeshActor;
class UMaterial;
class UMaterialInstanceConstant;
class UTexture2D;

UCLASS()
class DEMOLITIONSIMULATOREDITOR_API UDemolitionEditorLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="Demolition|Equipment")
    static bool RefreshEquipment(UDemolitionCatalog* Catalog);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool ReadyCollision(UWorld* World);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool AddDaylight(UWorld* World,const TArray<FVector>& FillPositions);

    UFUNCTION(BlueprintCallable, Category="Demolition")
    static AActor* PlantSite(UWorld* World,FName Id,UStaticMesh* Mesh,const TArray<FTransform>& Transforms,bool bGround);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool ValidateLanding(UWorld* World,const FTransform& Ground,bool bVehicle);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool FindWorkPosition(ADestructibleAssetActor* Root,UStaticMesh* Deck,FVector Aim,FVector Preferred,
        const TArray<ADestructibleAssetActor*>& Removable);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool VerifyWorkPosition(ADestructibleAssetActor* Root);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool VerifyDaylight(UWorld* World,int32 ExpectedFills);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static UStaticMesh* ImportLandmark(const FString& SourceFile,const FString& PackagePath,
        const TArray<UMaterialInterface*>& Bindings,const TArray<FVector>& Hull);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static int32 InspectLandmark(UStaticMesh* Mesh,bool bFragment);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool AddPrototype(UDemolitionCatalog* Catalog,FName TypeId,FName Variant,UStaticMesh* Mesh,
        const TArray<UStaticMesh*>& Parts,const TArray<int32>& Weights);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool SetSurface(UDemolitionCatalog* Catalog,FName Code,UMaterialInterface* Surface);
    UFUNCTION(BlueprintCallable,Category="Demolition|Landmarks")
    static bool CheckPrototype(const FAssetSpec& Spec,UStaticMesh* Mesh,const TArray<UStaticMesh*>& Parts);
    UFUNCTION(BlueprintCallable,Category="Demolition|Import")
    static UStaticMesh* ImportStaticMesh(const FString& SourceFile,const FString& DestinationPath,bool bCollision);
    UFUNCTION(BlueprintCallable,Category="Demolition|Import")
    static UTexture2D* ImportTexture(const FString& SourceFile,const FString& DestinationPath,FName Kind);
    UFUNCTION(BlueprintCallable,Category="Demolition|Import")
    static bool EnsureCollision(UStaticMesh* Mesh);
    UFUNCTION(BlueprintCallable,Category="Demolition|Material")
    static UMaterial* CreateMasterMaterial(const FString& PackagePath,bool bGlass);
    UFUNCTION(BlueprintCallable,Category="Demolition|Material")
    static UMaterialInstanceConstant* CreatePbrInstance(const FString& PackagePath,UMaterialInterface* Parent,
        UTexture2D* BaseColor,UTexture2D* Normal,UTexture2D* Orm,float Opacity);
    UFUNCTION(BlueprintCallable,Category="Demolition|Material")
    static bool BindMaterial(UStaticMesh* Mesh,FName SlotName,UMaterialInterface* Material);
    UFUNCTION(BlueprintCallable,Category="Demolition|Data")
    static UDemolitionCatalog* BuildCatalog(const FString& JsonFile,const FString& PackagePath);
    UFUNCTION(BlueprintCallable,Category="Demolition|Data")
    static UDataTable* BakeDataTable(UDemolitionCatalog* Catalog,const FString& PackagePath,bool bEquipment);
    UFUNCTION(BlueprintCallable,Category="Demolition|Data")
    static bool SetEquipmentMesh(UDemolitionCatalog* Catalog,FName Node,UStaticMesh* Mesh);
    UFUNCTION(BlueprintCallable,Category="Demolition|Level")
    static ADestructibleAssetActor* SpawnAsset(UWorld* World,UDemolitionCatalog* Catalog,FName StableId,FName TypeId,
        const FTransform& Transform,UStaticMesh* Mesh,const TArray<UStaticMesh*>& Parts,
        const TArray<int32>& Weights,const TArray<FTransform>& LocalTransforms);
    UFUNCTION(BlueprintCallable,Category="Demolition|Level")
    static bool SetSupports(ADestructibleAssetActor* Lower,const TArray<ADestructibleAssetActor*>& Uppers,int32 CollapseDamage);
    UFUNCTION(BlueprintCallable,Category="Demolition|Level")
    static AStaticMeshActor* SpawnBackground(UWorld* World,FName Id,UStaticMesh* Mesh,const FTransform& Transform,bool bSolid);
    UFUNCTION(BlueprintCallable,Category="Demolition|Level")
    static ADemolitionWorkPad* SpawnWorkPad(UWorld* World,int32 Index,const FTransform& GroundTransform,bool bVehicle);
    UFUNCTION(BlueprintCallable,Category="Demolition|Level")
    static APlayerStart* SpawnPlayerStart(UWorld* World,const FTransform& Transform);
    UFUNCTION(BlueprintCallable,Category="Demolition|Level")
    static ADemolitionWorkPad* SpawnExcavatorStart(UWorld* World,int32 Index,const FTransform& GroundTransform);
    UFUNCTION(BlueprintCallable,Category="Demolition|Save")
    static bool SaveAsset(UObject* Asset);
    UFUNCTION(BlueprintCallable,Category="Demolition|Save")
    static bool SaveLevel(UWorld* World,const FString& PackagePath);
};
