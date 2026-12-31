using UnrealBuildTool;

public class SpaceFighter : ModuleRules
{
	public SpaceFighter(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"AudioMixer",
			"InputCore",
			"EnhancedInput"
		});
	}
}
