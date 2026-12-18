using UnrealBuildTool;

public class DemolitionSimulatorTarget : TargetRules
{
    public DemolitionSimulatorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("DemolitionSimulator");
    }
}
