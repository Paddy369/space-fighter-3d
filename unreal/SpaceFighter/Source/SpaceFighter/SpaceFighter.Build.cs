using UnrealBuildTool;

public class SpaceFighter : ModuleRules
{
	public SpaceFighter(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PrivateDependencyModuleNames.AddRange(new[] { "ProceduralMeshComponent", "RenderCore", "SlateCore" });

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"AudioMixer",
			"InputCore",
			"EnhancedInput"
		});

		if (Target.Type == TargetType.Game)
		{
			RuntimeDependencies.Add("$(TargetOutputDir)/ASSETS_CREDITS.md",
				System.IO.Path.GetFullPath(System.IO.Path.Combine(ModuleDirectory, "../../../../ASSETS_CREDITS.md")),
				StagedFileType.NonUFS);
			RuntimeDependencies.Add("$(ProjectDir)/Config/SpaceFighterConfig.ini",
				System.IO.Path.GetFullPath(System.IO.Path.Combine(ModuleDirectory, "../../Config/SpaceFighterConfig.ini")),
				StagedFileType.NonUFS);
		}
	}
}
