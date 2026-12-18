#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DemolitionAudioSubsystem.generated.h"

class USoundWave;
class USoundConcurrency;
class USoundAttenuation;
class UAudioComponent;
class UDemolitionSaveGame;

UCLASS()
class DEMOLITIONSIMULATOR_API UDemolitionAudioSubsystem : public UWorldSubsystem
{
    GENERATED_BODY()
public:
    void LoadBank();
    void Start(UDemolitionSaveGame* Settings);
    virtual void Deinitialize() override;
    void ApplyMix();
    void Cue(FName Event, FName Set, FVector Position = FVector::ZeroVector, float Pitch = 1.f);
    void Vehicle(USceneComponent* Mount, float Engine, float Drive, float Work);
    void Tension(float Level);
    int32 Loaded() const { return Waves.Num(); }
    int32 Variants(FName Set) const;
    TMap<FName,int32> Requested, Played;
    int32 PeakVoices = 0;
    int32 Limited = 0;
    static constexpr int32 VoiceLimit = 20;
private:
    struct FVoice
    {
        TWeakObjectPtr<UAudioComponent> Component;
        FName Event, Set;
        float Gain;
        bool bLoop;
    };
    TArray<FVoice> Voices;
    UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves;
    UPROPERTY() TObjectPtr<USoundConcurrency> Ceiling;
    UPROPERTY() TObjectPtr<USoundAttenuation> Distance;
    UPROPERTY() TObjectPtr<UDemolitionSaveGame> Mix;
    UPROPERTY() TObjectPtr<class UDemolitionLimiterPreset> Limiter;
    TMap<FName,TArray<int32>> Sets;
    TMap<FName,int32> Previous;
    TMap<FName,double> LastPlay;
    float ComboDetune=1.f;
    void Play(FName Event,FName Set,FVector Where,float Pitch,float Gain,bool bLoop,USceneComponent* Mount=nullptr);
    void Loop(FName Event,FName Set,float Gain,float Pitch,USceneComponent* Mount=nullptr);
    float Volume(FName Event) const;
};
