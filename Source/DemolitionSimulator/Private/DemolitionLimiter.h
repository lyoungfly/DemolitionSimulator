#pragma once
#include "Sound/SoundEffectSubmix.h"
#include "DemolitionLimiter.generated.h"

struct FDemolitionLimiterSettings {};
class FDemolitionLimiter final : public FSoundEffectSubmix
{
public:
    virtual void OnProcessAudio(const FSoundEffectSubmixInputData& In, FSoundEffectSubmixOutputData& Out) override
    {
        // Stereo-linked, unity slope up to the knee, continuous first derivative.
        // Same attenuation on all channels preserves a spatial source's pan.
        constexpr float Makeup=4.5f, Knee=.44f, Headroom=.38f;
        const float* Src=In.AudioBuffer->GetData();
        float* Dst=Out.AudioBuffer->GetData();
        for (int32 I=0; I<In.NumFrames; ++I)
        {
            float Peak=0;
            for (int32 C=0; C<In.NumChannels; ++C) Peak=FMath::Max(Peak,FMath::Abs(Src[C])*Makeup);
            const float Gain=Peak<=Knee ? Makeup : Makeup*(Knee+Headroom*tanhf((Peak-Knee)/Headroom))/Peak;
            for (int32 C=0; C<In.NumChannels; ++C) Dst[C]=Src[C]*Gain;
            Src+=In.NumChannels;
            Dst+=Out.NumChannels;
        }
    }
};

UCLASS(Transient)
class UDemolitionLimiterPreset final : public USoundEffectSubmixPreset
{
    GENERATED_BODY()
public:
    FDemolitionLimiterSettings Settings;
    EFFECT_PRESET_METHODS(DemolitionLimiter)
};
