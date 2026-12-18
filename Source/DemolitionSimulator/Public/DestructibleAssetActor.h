#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DemolitionCatalog.h"
#include "DestructibleAssetActor.generated.h"

class UGeometryCollectionComponent;
class UDemolitionWorldSubsystem;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
struct FRootProgress;

UCLASS(BlueprintType)
class DEMOLITIONSIMULATOR_API ADestructibleAssetActor : public AActor
{
    GENERATED_BODY()
public:
    ADestructibleAssetActor();
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FName StableId;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) FAssetSpec Spec;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> IntactMesh;
    UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly) TArray<TObjectPtr<UStaticMeshComponent>> Chunks;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) TArray<TObjectPtr<ADestructibleAssetActor>> SupportedDependents;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) TArray<TObjectPtr<AActor>> SupportedScenery;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) FTransform WorkPosition;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) FVector WorkContact = FVector::ZeroVector;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) bool bHasAccess = false;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) bool bNeedsDeck = false;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) bool bCrouchAccess = false;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) TSoftObjectPtr<UStaticMesh> WorkDeck;
    UPROPERTY(EditInstanceOnly, BlueprintReadWrite) TArray<TObjectPtr<ADestructibleAssetActor>> AccessBlockers;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, meta=(ClampMin="0")) int32 CollapseDamage = 850;
    UPROPERTY(EditAnywhere, BlueprintReadOnly) bool bTrainingProxy = false;
    UFUNCTION(BlueprintCallable, Category="Demolition") UGeometryCollectionComponent* PrepareChaos();
    void Configure(FName Id, const FAssetSpec& Data, UStaticMesh* Mesh, bool bProxy = false);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    bool Restore();
    bool Impact(int32 Tier, int32 Damage, FVector Point, FVector Direction, float Impulse, UPrimitiveComponent* Contact = nullptr);
    void Recover(UStaticMeshComponent* Part, FVector Center);
    static bool Penetrates(int32 Tier, const FAssetSpec& Data) { return Tier >= Data.MinTier && Tier <= 4; }
private:
    UPROPERTY(Transient) TObjectPtr<UGeometryCollectionComponent> ChaosProxy;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Surfaces;
    friend class UDemolitionWorldSubsystem;
    UFUNCTION()
    void OnDebrisHit(UPrimitiveComponent* Chunk,AActor* Other,UPrimitiveComponent* Surface,
                     FVector NormalImpulse,const FHitResult& Hit);
    double NextBounce=0;
    bool Split();
    int32 ClosestZone(FVector Point, UPrimitiveComponent* Contact, const TArray<uint8>& Stages, uint8 Stage) const;
    void SetDamageLook(float Fraction, float Flash);
    void Release(int32 Zone, FVector Dir, float Impulse);
    bool ApplyHit(int32 Damage, FVector Point, FVector Direction, float Impulse, UPrimitiveComponent* Contact, bool bStructural);
    float Pulse = 0;
    float DamageFraction = 0;
};
