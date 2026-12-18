#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "DemolitionPlayerController.generated.h"

class ADemolitionCharacter;
class ADemolitionExcavatorPawn;
class ADestructibleAssetActor;
class UDemolitionSaveSubsystem;
class UDemolitionWorldSubsystem;
class UDemolitionEconomyComponent;
class UInputMappingContext;
class SDemolitionOverlay;

UCLASS()
class DEMOLITIONSIMULATOR_API ADemolitionPlayerController : public APlayerController
{
    GENERATED_BODY()
public:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void PlayerTick(float DeltaSeconds) override;
    virtual void SetupInputComponent() override;
    UPROPERTY() TObjectPtr<ADemolitionCharacter> Worker;
    UPROPERTY() TObjectPtr<ADemolitionExcavatorPawn> Machine;
    UPROPERTY() TObjectPtr<UDemolitionSaveSubsystem> Save;
    UPROPERTY() TObjectPtr<UDemolitionWorldSubsystem> Site;
    UPROPERTY() TObjectPtr<UDemolitionEconomyComponent> Bank;
    UPROPERTY() TObjectPtr<ADestructibleAssetActor> Focus;
    bool bMenu = false;
    float RangeShortfall = 0;
    static FVector2D LookDegrees(FVector2D Delta,float Sensitivity,bool Invert);
    void AdjustSetting(int32 Id,float Value);
    void CaptureGameMouse();
    bool Driving() const;
    void ToggleMenu();
    void Choose(int32 Tier);
    void MenuAction(int32 Index);
    void Summon();
    bool PossessionSwitch();
    bool TravelToPad(int32 Pad);
    bool TravelToTarget();
    void TravelToMap(int32 Map);
    void RefreshTarget();
private:
    UPROPERTY() TObjectPtr<UInputMappingContext> Context;
    UPROPERTY() TObjectPtr<class AStaticMeshActor> Lift;
    UPROPERTY() TObjectPtr<class AStaticMeshActor> HighDeck;
    void UpdateDecks(bool bRequestHigh=false);
    UPROPERTY() TObjectPtr<ADestructibleAssetActor> LastTarget;
    TSharedPtr<struct FStreamableHandle> WorkParts;
    double NextPassage = 0;
    bool bWorkCrouch = false;
    void CheckPassages();
    TSharedPtr<SDemolitionOverlay> Overlay;
    FVector SafeWorker = FVector::ZeroVector;
    float FocusDelay = 0;
    float AutoSaveDelay = 0;
    int64 SavedSequence = 0;
    int32 PendingTool = 0;
    bool bTravel = false;
    uint64 LastSeatFrame = MAX_uint64;
    bool bSettingsDirty = false;
    bool bLeavingCab = false;
    void Look(const struct FInputActionValue& Value);
    bool CanStand(FVector Position, FVector& Out, bool bCheckPath) const;
    bool MachinePad(FTransform& Out, int32 Required = -1) const;
    void EmergencyReturn();
    void OnKey(int32 Code);
    void ReleaseCharge();
    void InstallInput();
    void ReloadMap();
};
