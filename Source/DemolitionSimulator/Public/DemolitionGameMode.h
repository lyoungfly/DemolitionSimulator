#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerState.h"
#include "DemolitionGameMode.generated.h"

class UDemolitionEconomyComponent;
class UDemolitionSaveSubsystem;

UCLASS()
class DEMOLITIONSIMULATOR_API ADemolitionWorkPad : public AActor
{
    GENERATED_BODY()
public:
    ADemolitionWorkPad();
    UPROPERTY(EditAnywhere, BlueprintReadWrite, meta=(ClampMin="0",ClampMax="2")) int32 Index = 0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bVehicle = false;
};

UCLASS()
class DEMOLITIONSIMULATOR_API ADemolitionPassage : public AActor
{
    GENERATED_BODY()
public:
    ADemolitionPassage();
    UPROPERTY(EditAnywhere, BlueprintReadWrite) FTransform Destination;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) FString PlaceName;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 AreaIndex = 1;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) float Radius = 115.f;
};

UCLASS()
class DEMOLITIONSIMULATOR_API ADemolitionPlayerState : public APlayerState
{
    GENERATED_BODY()
public:
    ADemolitionPlayerState();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UDemolitionEconomyComponent> Economy;
};

UCLASS()
class DEMOLITIONSIMULATOR_API ADemolitionGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ADemolitionGameMode();
    virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
    virtual void StartPlay() override;
private:
    void CreateTestYard(UDemolitionSaveSubsystem* Save);
};
