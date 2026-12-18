#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "DemolitionWorldSubsystem.h"
#include "DemolitionExcavatorPawn.generated.h"

class UBoxComponent;
class USpringArmComponent;
class UCameraComponent;
class UStaticMeshComponent;

UCLASS(ClassGroup=Movement,meta=(BlueprintSpawnableComponent))
class DEMOLITIONSIMULATOR_API UDemolitionTrackMovement : public UPawnMovementComponent
{
    GENERATED_BODY()
public:
    UDemolitionTrackMovement();
    float Throttle = 0, Turn = 0, Speed = 0;
    void Brake();
    void StepTracks(float Dt);
    virtual void TickComponent(float Dt, ELevelTick Kind, FActorComponentTickFunction* Function) override;
};

UCLASS(BlueprintType)
class DEMOLITIONSIMULATOR_API ADemolitionExcavatorPawn : public APawn
{
    GENERATED_BODY()
public:
    ADemolitionExcavatorPawn();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UBoxComponent> Hull;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Chassis;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Cab;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Boom;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Stick;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Bucket;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Seat;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USceneComponent> Entry;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UDemolitionTrackMovement> Tracks;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USpringArmComponent> Arm;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UCameraComponent> Camera;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float CabYaw = 0;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float BoomPitch = 33;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float StickPitch = -103;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) float BucketPitch = -40;
    virtual UPawnMovementComponent* GetMovementComponent() const override;
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    void Control(float Dt, float Yaw, float Lift, float Reach, float Curl);
    void Strike(bool Heavy);
    void StopWork();
    void ResetPose();
    void ToggleWideView();
    bool bWideView = false;
    bool bManual = false;
    void ToggleManual();
    void Zoom(float Delta);
    float Shortfall(FVector Point) const;
    virtual void CalcCamera(float Dt,FMinimalViewInfo& Out) override;
    float TargetLength=960;
    bool Busy() const { return Time >= 0; }
    FVector Tooth(int32 Index) const;
    static FVector Extents() { return {201,141,55}; }
private:
    friend class FUpgradeHighReach;
    FVector BoomTarget(FVector WorldPoint) const;
    void Pose();
    void Assemble();
    FDemolitionSwing Swing;
    float Time = -1;
    double NextStrike = 0;
    float StartYaw = 0, StartBoom = 0, StartStick = 0, StartBucket = 0;
    float AimYaw=0, AimBoom=0, AimStick=0, AimBucket=0;
    float Load=0, Work=0, Rumble=1;
    bool bSounding=false;
    void Solve(FVector Target);
    FVector Prev[3];
};
