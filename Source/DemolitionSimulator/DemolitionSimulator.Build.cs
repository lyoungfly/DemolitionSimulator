using UnrealBuildTool;

public class DemolitionSimulator : ModuleRules
{
    public DemolitionSimulator(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;
        PublicDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput",
            "PhysicsCore", "GeometryCollectionEngine"
        });
        PrivateDependencyModuleNames.AddRange(new[] { "Slate", "SlateCore", "Json", "AssetRegistry", "UMG", "RHI", "AudioMixer", "SignalProcessing" });
    }
}
