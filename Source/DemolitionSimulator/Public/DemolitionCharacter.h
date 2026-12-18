#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "DemolitionWorldSubsystem.h"
#include "DemolitionCharacter.generated.h"

class UCameraComponent;
class UStaticMeshComponent;

struct FDemolitionInputWindow
{
    double Until = -1;
    void Arm(double Now,double Seconds) { Until=Now+Seconds; }
    bool Take(double Now)
    {
        const bool Ready=Until>=Now;
        Until=-1;
        return Ready;
    }
};

UCLASS()
class DEMOLITIONSIMULATOR_API ADemolitionCharacter : public ACharacter
{
    GENERATED_BODY()
public:
    ADemolitionCharacter();
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UCameraComponent> Camera;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<USceneComponent> Grip;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> ToolMesh;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> LeftHand;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> RightHand;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> LeftArm;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> RightArm;
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void Landed(const FHitResult& Hit) override;
    virtual void OnStartCrouch(float Adjust,float Scaled) override;
    virtual void OnEndCrouch(float Adjust,float Scaled) override;
    virtual void CalcCamera(float DeltaTime,FMinimalViewInfo& Out) override;
    void SetTool(int32 Tier);
    void Strike(bool Heavy);
    void Charge(bool Pressed);
    void CancelAction();
    void Walk(float Ahead, float Side, bool Sprint);
    void BufferJump();
    bool Busy() const { return Elapsed >= 0 || bCharging; }
    float ChargeLevel() const { return FMath::Clamp(ChargeTime/.75f,0.f,1.f); }
    int32 CurrentTier = 1;
    static constexpr double JumpGrace=.12;
    static constexpr double AttackGrace=.18;
    bool IsLeftPunch() const { return bLeft; }
    bool Charging() const { return bCharging; }
private:
    UPROPERTY() TObjectPtr<UStaticMesh> FistL;
    UPROPERTY() TObjectPtr<UStaticMesh> FistR;
    UPROPERTY() TObjectPtr<UStaticMesh> Holding;
    void Pose(float Phase,float Bob);
    void TryJump();
    FDemolitionSwing Swing;
    FDemolitionInputWindow JumpWindow, AttackWindow;
    float Elapsed=-1, ChargeTime=0, Freeze=0, RecoveryRate=1, Kick=0, KickAge=1, Eye=72, Fov=88;
    float BobPhase=0, LandAge=1, Landing=0, Stride=0;
    double LastGround=-10;
    bool bCharging=false, bLeft=false, bContact=false, bSprint=false, bJumpSpent=false;
};
