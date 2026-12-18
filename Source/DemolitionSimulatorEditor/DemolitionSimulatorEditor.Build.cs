using UnrealBuildTool;

public class DemolitionSimulatorEditor : ModuleRules
{
    public DemolitionSimulatorEditor(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "DemolitionSimulator" });
        PrivateDependencyModuleNames.AddRange(new[] {
            "UnrealEd", "AssetTools", "AssetRegistry", "LevelEditor", "MaterialEditor",
            "PhysicsCore", "StaticMeshEditor", "Json", "MeshDescription", "StaticMeshDescription"
        });
    }
}
