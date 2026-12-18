#include "DemolitionAudioSubsystem.h"
#include "DemolitionEconomy.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundConcurrency.h"
#include "DemolitionLimiter.h"
#include "AudioMixerBlueprintLibrary.h"

void UDemolitionAudioSubsystem::LoadBank()
{
    if (!Waves.IsEmpty()) return;
    IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry").Get();
    const FString Path(TEXT("/Game/Demolition/Audio"));
    if (!FPlatformProperties::RequiresCookedData()) Registry.ScanPathsSynchronous({Path},false);
    TArray<FAssetData> Found;
    Registry.GetAssetsByPath(*Path,Found,true);
    for (const auto& Asset : Found)
    {
        auto* Wave = Cast<USoundWave>(Asset.GetAsset());
        if (!Wave || Wave->Duration <= 0) continue;
        FString Key = Wave->GetName();
        Key.RemoveFromStart(TEXT("SFX_"));
        int32 Split;
        if (Key.FindLastChar('_',Split) && Key.Len()-Split==3 && Key.Right(2).IsNumeric()) Key.LeftInline(Split);
        Sets.FindOrAdd(FName(*Key)).Add(Waves.Add(Wave));
    }
    Ceiling = NewObject<USoundConcurrency>(this);
    Ceiling->Concurrency.MaxCount = VoiceLimit;
    Ceiling->Concurrency.ResolutionRule = EMaxConcurrentResolutionRule::PreventNew;
    Distance = NewObject<USoundAttenuation>(this);
    auto& A = Distance->Attenuation;
    A.bAttenuate = A.bSpatialize = true;
    A.AttenuationShape = EAttenuationShape::Sphere;
    A.AttenuationShapeExtents = FVector(1450,0,0);
    A.FalloffDistance = 6400;
    A.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
    A.bAttenuateWithLPF = true;
    A.LPFRadiusMin = 1650;
    A.LPFRadiusMax = 5200;
    UE_LOG(LogTemp,Display,TEXT("DSA_AUDIO loaded=%d groups=%d"),Waves.Num(),Sets.Num());
}

int32 UDemolitionAudioSubsystem::Variants(FName Set) const
{
    const auto* Pool = Sets.Find(Set);
    return Pool ? Pool->Num() : 0;
}

void UDemolitionAudioSubsystem::Start(UDemolitionSaveGame* Settings)
{
    Mix = Settings;
    if (!Limiter && GetWorld()->GetAudioDeviceRaw())
    {
        Limiter=NewObject<UDemolitionLimiterPreset>(this);
        UAudioMixerBlueprintLibrary::AddMasterSubmixEffect(this,Limiter);
    }
    LoadBank();
    GetWorld()->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this,[this]()
    {
        Loop("Ambient",FName(*FString::Printf(TEXT("Ambient_%d"),Mix->CurrentMap)),.042f,1);
    }));
}

void UDemolitionAudioSubsystem::Deinitialize()
{
    for (auto& V : Voices) if (V.Component.IsValid()) V.Component->Stop();
    Voices.Reset();
    if (Limiter && GetWorld() && GetWorld()->GetAudioDeviceRaw())
        UAudioMixerBlueprintLibrary::RemoveMasterSubmixEffect(this,Limiter);
    Limiter=nullptr;
    Super::Deinitialize();
}

float UDemolitionAudioSubsystem::Volume(FName Event) const
{
    if (!Mix) return 1;
    const bool UI = Event=="Cash" || Event=="Upgrade" || Event=="UI" || Event=="Ambient";
    return Mix->MasterVolume * (UI ? 1.f : Event=="Excavator" ? Mix->VehicleVolume : Mix->DestructionVolume);
}

void UDemolitionAudioSubsystem::ApplyMix()
{
    Voices.RemoveAll([](const FVoice& V){return !V.Component.IsValid() || !V.Component->IsPlaying();});
    // A shared peak budget also covers the three engine loops, footsteps and UI.
    float Sum = 0;
    for (const auto& V : Voices) Sum += V.Gain*Volume(V.Event);
    const float Scale = 2.f*.98f/FMath::Max(.98f,Sum);
    for (auto& V : Voices) V.Component->SetVolumeMultiplier(V.Gain*Volume(V.Event)*Scale);
}

void UDemolitionAudioSubsystem::Cue(FName Event,FName Set,FVector Position,float Pitch)
{
#if WITH_DEV_AUTOMATION_TESTS
    static const bool TrailerCue=FParse::Param(FCommandLine::Get(),TEXT("DemolitionTrailer"));
    if (TrailerCue)
        UE_LOG(LogTemp,Display,TEXT("DST_SOUND %llu %s %s %.4f"),GFrameCounter,*Event.ToString(),*Set.ToString(),Pitch);
#endif
    const float Gain = Event=="Cash" ? .108f : Event=="Step" ? .067f : Event=="Debris" ? .105f :
        Event=="Collapse" ? .36f : Event=="Break" ? .33f : Event=="UI" ? .115f :
        Event=="Swing" ? .168f : .255f;
    Play(Event,Set,Position,Pitch,Gain,false);
}

void UDemolitionAudioSubsystem::Play(FName Event,FName Set,FVector Where,float Pitch,float Gain,bool bLoop,USceneComponent* Mount)
{
    ++Requested.FindOrAdd(Event);
    const auto* Pool = Sets.Find(Set);
    if (!Pool || Pool->IsEmpty() || !GetWorld()->AllowAudioPlayback() || !GetWorld()->HasBegunPlay()) return;
    const double Now = GetWorld()->GetTimeSeconds();
    const int32 Cap = Event=="Collapse" ? 2 : Event=="Debris" ? 4 : Event=="Break" ? 5 :
        Event=="Cash" ? 2 : Event=="Excavator" ? 6 : 4;
    const double Gap = bLoop ? 0 : Event=="Cash" ? .086 : Event=="Collapse" ? .58 :
        Event=="Debris" ? .036 : Event=="Break" ? .032 : .012;
    int32 Count=0;
    Voices.RemoveAll([](const FVoice& V){return !V.Component.IsValid() || !V.Component->IsPlaying();});
    for (const auto& V : Voices) Count += V.Event==Event;
    const auto* Last = LastPlay.Find(Event);
    if (Count>=Cap || Voices.Num()>=VoiceLimit || (Last && Now-*Last<Gap))
    {
        ++Limited;
        return;
    }
    int32 Choice = FMath::RandHelper(Pool->Num());
    if (const int32* Old = Previous.Find(Set); Old && *Old==Choice && Pool->Num()>1)
        Choice = (Choice+1+FMath::RandHelper(Pool->Num()-1))%Pool->Num();
    auto* Wave = Waves[(*Pool)[Choice]].Get();
    if (!bLoop)
    {
        Gain *= FMath::FRandRange(.92f,1.08f);
        // Detune each cash phrase as a unit so random jitter cannot reverse the ascending scale.
        if (Event=="Cash")
        {
            if (Pitch<=1.001f) ComboDetune=FMath::FRandRange(.94f,1.06f);
            Pitch *= ComboDetune;
        }
        else Pitch *= FMath::FRandRange(.94f,1.06f);
    }
    const bool Flat = Event=="UI" || Event=="Upgrade" || Event=="Cash" || Event=="Ambient" || Event=="Tension" || Event=="Swing";
    const float Initial = 2.f*Gain*Volume(Event);
    UAudioComponent* C = Mount ?
        UGameplayStatics::SpawnSoundAttached(Wave,Mount,NAME_None,FVector::ZeroVector,FRotator::ZeroRotator,
            EAttachLocation::KeepRelativeOffset,true,Initial,Pitch,0,Distance,Ceiling) :
        Flat ? UGameplayStatics::SpawnSound2D(this,Wave,Initial,Pitch,0,Ceiling) :
        UGameplayStatics::SpawnSoundAtLocation(this,Wave,Where,FRotator::ZeroRotator,Initial,Pitch,0,Distance,Ceiling);
    if (!C || !C->IsPlaying()) return;
    Voices.Add({C,Event,Set,Gain,bLoop});
    Previous.Add(Set,Choice);
    LastPlay.Add(Event,Now);
    ++Played.FindOrAdd(Event);
    PeakVoices=FMath::Max(PeakVoices,Voices.Num());
    ApplyMix();
}

void UDemolitionAudioSubsystem::Loop(FName Event,FName Set,float Gain,float Pitch,USceneComponent* Mount)
{
    for (int32 I=Voices.Num()-1; I>=0; --I)
    {
        FVoice& V = Voices[I];
        if (V.Set!=Set || !V.bLoop || !V.Component.IsValid() || !V.Component->IsPlaying()) continue;
        if (Gain<0)
        {
            V.Component->FadeOut(.09f,0);
            Voices.RemoveAtSwap(I);
        }
        else
        {
            V.Gain=Gain;
            V.Component->SetPitchMultiplier(Pitch);
        }
        return;
    }
    if (Gain>=0) Play(Event,Set,{},Pitch,Gain,true,Mount);
}

void UDemolitionAudioSubsystem::Vehicle(USceneComponent* Mount,float Engine,float Drive,float Work)
{
    Loop("Excavator","Excavator_Diesel",Mount ? .125f+.124f*Engine : -1.f,.84f+.59f*Engine,Mount);
    Loop("Excavator","Excavator_Track",Mount && Drive>.012f ? .133f*Drive : -1.f,.69f+.72f*Drive,Mount);
    Loop("Excavator","Excavator_Hydraulic",Mount && Work>.02f ? .129f*Work : -1.f,.85f+.31f*Work,Mount);
    ApplyMix();
}

void UDemolitionAudioSubsystem::Tension(float Level)
{
    Loop("Tension","Charge_Tension",Level<0 ? -1.f : .056f+.12f*Level,.77f+.61f*FMath::Max(Level,0.f));
    ApplyMix();
}
