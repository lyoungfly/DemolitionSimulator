using UnrealBuildTool;

public class DemolitionSimulatorEditorTarget : TargetRules
{
    public DemolitionSimulatorEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("DemolitionSimulator");
        ExtraModuleNames.Add("DemolitionSimulatorEditor");
    }
}
