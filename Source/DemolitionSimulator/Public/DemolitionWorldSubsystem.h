#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DemolitionWorldSubsystem.generated.h"

class ADestructibleAssetActor;
class UDemolitionEconomyComponent;
class UStaticMeshComponent;
class UMaterialInterface;
struct FAssetSpec;

inline constexpr ECollisionChannel DemolitionTrace = ECC_GameTraceChannel1;

struct FDemolitionSwing
{
    int32 Tier = 0;
    bool bHeavy = false;
    bool bShockSent = false;
    bool bConnected=false, bMajor=false;
    TSet<FName> Hit;
    void Reset(int32 Tool, bool Heavy) { Tier = Tool; bHeavy = Heavy; bShockSent = bConnected = bMajor = false; Hit.Reset(); }
};

struct FDemolitionPopup
{
    int64 Gold;
    double Start;
};

UCLASS(BlueprintType)
class DEMOLITIONSIMULATOR_API UDemolitionWorldSubsystem : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    UPROPERTY(Transient, BlueprintReadOnly) TObjectPtr<UDemolitionEconomyComponent> Economy;
    TMap<FName,TWeakObjectPtr<ADestructibleAssetActor>> Roots;
    int64 ContractValue = 0;
    int64 Earned = 0;
    int64 ComboGold = 0;
    int32 Combo = 0;
    // A breakdown of ordinary ledger deltas. Never credit a second reward.
    int64 StructuralGold = 0;
    int32 StructuralBreaks = 0;
    int64 ChainGold = 0;
    int32 ChainBreaks = 0;
    double ChainEnd = 0;
    void RecordSupportLoss(int64 Delta, bool bBroken);
    int32 AwakeDebris() const;
    double ComboEnd = 0;
    double NoticeEnd = 0;
    FString Notice;
    TArray<FDemolitionPopup> Popups;
    TWeakObjectPtr<ADestructibleAssetActor> LastContact;
    double ContactEnd = 0;
    static constexpr double ComboWindow = 3.5;
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override;
    void Bind(UDemolitionEconomyComponent* Component);
    bool RegisterRoot(ADestructibleAssetActor* Root);
    void Message(const FString& Text, float Seconds = 2);
    bool AimHand(AActor* User,FVector Eye,FVector Aim,int32 Tier,FHitResult& Hit) const;
    double MarkerEnd = 0;
    bool bShatter = false;
    void QueueSupport(ADestructibleAssetActor* Parent);
    void AdvanceSupports(float Dt);
    static constexpr int32 MaxLaunches=10;
    static constexpr int32 MaxBodies=112;
    static constexpr int32 MaxRoots=3;
    int32 WaveTicks=0, PeakRoots=0, PeakLaunches=0;
    void Sweep(AActor* User, const FVector& From, const FVector& To, FDemolitionSwing& Swing);
    void Shock(AActor* User, FVector Point, FDemolitionSwing& Swing, float Radius);
    void Launch(UStaticMeshComponent* Part, FVector Direction, float Impulse);
    void Burst(const FAssetSpec& Spec, FVector Where, FVector Normal, bool bFine);
    void Recall(FVector Center);
    static UStaticMeshComponent* Shape(AActor* Actor, USceneComponent* Parent, FName Form,
        FVector Location, FVector Scale, FLinearColor Color, bool bSolid = false);
private:
    struct FBody { TWeakObjectPtr<UStaticMeshComponent> Part; double Since; double Still; };
    struct FChip
    {
        TWeakObjectPtr<UStaticMeshComponent> Mesh;
        FVector Velocity;
        float Life, Duration, Size;
        bool Dust;
    };
    UPROPERTY() TArray<TObjectPtr<class UStaticMesh>> Shards;
    UPROPERTY() TObjectPtr<UMaterialInterface> Dust;
    UPROPERTY() TObjectPtr<UMaterialInterface> Crystal;
    UPROPERTY() TObjectPtr<UStaticMesh> Plane;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> SpareChips;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> SpareDust;
    void PrimeEffects();
    void Confirm(ADestructibleAssetActor* Root,FDemolitionSwing& Swing,int32 Before);
    TArray<FBody> Bodies;
    struct FPendingBody { TWeakObjectPtr<UStaticMeshComponent> Part; FVector Direction; float Impulse; };
    TArray<FPendingBody> PendingBodies;
    TArray<FChip> Chips;
    UPROPERTY(Transient) TObjectPtr<AActor> EffectHost;
    int32 Launched = 0;
    uint64 LaunchFrame=MAX_uint64;
    void BeginBudget();
    void OnPaid(FName Id, int64 Gold);
};
