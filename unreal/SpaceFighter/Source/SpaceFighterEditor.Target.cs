using UnrealBuildTool;
using System.Collections.Generic;

public class SpaceFighterEditorTarget : TargetRules
{
	public SpaceFighterEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("SpaceFighter");
	}
}
