#include "GameConfig.h"

#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
	FSpaceGameConfig ActiveConfig;
	TArray<FString> LoadedPaths;
	bool bConfigLoaded = false;
	EGameDifficulty SelectedDifficulty = EGameDifficulty::Easy;

	bool ParseFloatValue(const FString& Text, float& OutValue)
	{
		FString Trimmed = Text.TrimStartAndEnd();
		// Allow European decimal comma as a convenience when hand-editing configs.
		Trimmed.ReplaceInline(TEXT(","), TEXT("."));
		if (Trimmed.IsEmpty() || !Trimmed.IsNumeric()) return false;
		const float Parsed = FCString::Atof(*Trimmed);
		if (!FMath::IsFinite(Parsed)) return false;
		OutValue = Parsed;
		return true;
	}

	bool ParseIntValue(const FString& Text, int32& OutValue)
	{
		float AsFloat = 0.f;
		if (!ParseFloatValue(Text, AsFloat)) return false;
		OutValue = FMath::RoundToInt(AsFloat);
		return true;
	}

	FString StripInlineComment(const FString& Raw)
	{
		int32 Semi = INDEX_NONE;
		int32 Hash = INDEX_NONE;
		Raw.FindChar(TEXT(';'), Semi);
		Raw.FindChar(TEXT('#'), Hash);
		int32 Cut = INDEX_NONE;
		if (Semi != INDEX_NONE && Hash != INDEX_NONE) Cut = FMath::Min(Semi, Hash);
		else if (Semi != INDEX_NONE) Cut = Semi;
		else if (Hash != INDEX_NONE) Cut = Hash;
		return (Cut != INDEX_NONE ? Raw.Left(Cut) : Raw).TrimStartAndEnd();
	}
}

void FSpaceGameConfig::ApplyFile(const FString& Path)
{
	TArray<FString> Lines;
	if (!FFileHelper::LoadFileToStringArray(Lines, *Path))
	{
		return;
	}

	FString Section;
	for (const FString& RawLine : Lines)
	{
		const FString Line = StripInlineComment(RawLine);
		if (Line.IsEmpty()) continue;

		if (Line.StartsWith(TEXT("[")) && Line.EndsWith(TEXT("]")))
		{
			Section = Line.Mid(1, Line.Len() - 2).TrimStartAndEnd();
			continue;
		}

		FString Key, Value;
		if (!Line.Split(TEXT("="), &Key, &Value)) continue;
		Key.TrimStartAndEndInline();
		Value.TrimStartAndEndInline();
		if (Key.IsEmpty() || Value.IsEmpty()) continue;

		auto ReadFloat = [&](const TCHAR* Name, float& Target, float MinVal, float MaxVal) -> bool
		{
			if (!Key.Equals(Name, ESearchCase::IgnoreCase)) return false;
			float Parsed = 0.f;
			if (ParseFloatValue(Value, Parsed))
			{
				Target = FMath::Clamp(Parsed, MinVal, MaxVal);
			}
			return true;
		};
		auto ReadInt = [&](const TCHAR* Name, int32& Target, int32 MinVal, int32 MaxVal) -> bool
		{
			if (!Key.Equals(Name, ESearchCase::IgnoreCase)) return false;
			int32 Parsed = 0;
			if (ParseIntValue(Value, Parsed))
			{
				Target = FMath::Clamp(Parsed, MinVal, MaxVal);
			}
			return true;
		};

		if (Section.Equals(TEXT("Player"), ESearchCase::IgnoreCase))
		{
			if (ReadFloat(TEXT("MaxSpeed"), PlayerMaxSpeed, 500.f, 50000.f)) continue;
			if (ReadFloat(TEXT("ThrustAcceleration"), PlayerThrustAcceleration, 500.f, 120000.f)) continue;
			if (ReadFloat(TEXT("StrafeAcceleration"), PlayerStrafeAcceleration, 500.f, 120000.f)) continue;
			if (ReadFloat(TEXT("BoostMultiplier"), PlayerBoostMultiplier, 1.0f, 5.0f)) continue;
			if (ReadFloat(TEXT("PassiveDrag"), PlayerPassiveDrag, 0.1f, 20.f)) continue;
			if (ReadFloat(TEXT("BrakeDrag"), PlayerBrakeDrag, 0.5f, 30.f)) continue;
			if (ReadFloat(TEXT("YawRateDeg"), PlayerYawRateDeg, 20.f, 720.f)) continue;
			if (ReadFloat(TEXT("TurnGrip"), PlayerTurnGrip, 0.f, 1.f)) continue;
			if (ReadFloat(TEXT("NoseClimb"), PlayerNoseClimb, 0.f, 4.f)) continue;
			if (ReadFloat(TEXT("FlipDuration"), PlayerFlipDuration, 0.4f, 3.f)) continue;
			if (ReadFloat(TEXT("FlipCooldown"), PlayerFlipCooldown, 0.f, 30.f)) continue;
			if (ReadFloat(TEXT("BoostDrainPerSec"), PlayerBoostDrainPerSec, 0.f, 200.f)) continue;
			if (ReadFloat(TEXT("BoostRegenPerSec"), PlayerBoostRegenPerSec, 0.f, 200.f)) continue;
			if (ReadFloat(TEXT("BoostRegenDelay"), PlayerBoostRegenDelay, 0.f, 15.f)) continue;
			if (ReadFloat(TEXT("MaxShield"), PlayerMaxShield, 10.f, 10000.f)) continue;
			if (ReadFloat(TEXT("MaxHull"), PlayerMaxHull, 10.f, 10000.f)) continue;
			if (ReadFloat(TEXT("ShieldRegenPerSec"), PlayerShieldRegenPerSec, 0.f, 1000.f)) continue;
			if (ReadFloat(TEXT("ShieldRegenDelay"), PlayerShieldRegenDelay, 0.f, 30.f)) continue;
			if (ReadFloat(TEXT("FireCooldown"), PlayerFireCooldown, 0.03f, 5.f)) continue;
			if (ReadFloat(TEXT("HeatPerShot"), PlayerHeatPerShot, 0.f, 1.f)) continue;
			if (ReadFloat(TEXT("HeatCooling"), PlayerHeatCooling, 0.05f, 10.f)) continue;
			if (ReadFloat(TEXT("HeatVent"), PlayerHeatVent, 0.1f, 0.99f)) continue;
			if (ReadFloat(TEXT("OverheatRate"), PlayerOverheatRate, 0.1f, 1.f)) continue;
			if (ReadFloat(TEXT("VentDamage"), PlayerVentDamage, 1.f, 5.f)) continue;
			if (ReadFloat(TEXT("VentShots"), PlayerVentShots, 0.f, 100.f)) continue;
			if (ReadFloat(TEXT("SalvoCooldown"), PlayerSalvoCooldown, 0.10f, 15.f)) continue;
			if (ReadFloat(TEXT("ProjectileSpeed"), PlayerProjectileSpeed, 4000.f, 80000.f)) continue;
			if (ReadFloat(TEXT("PrimaryDamage"), PlayerPrimaryDamage, 1.f, 1000.f)) continue;
			if (ReadFloat(TEXT("BeamDamage"), PlayerBeamDamage, 1.f, 1000.f)) continue;
			if (ReadFloat(TEXT("BoltDamage"), PlayerBoltDamage, 1.f, 1000.f)) continue;
			if (ReadFloat(TEXT("RocketDamage"), PlayerRocketDamage, 1.f, 1000.f)) continue;
			if (ReadFloat(TEXT("SalvoDamage"), PlayerSalvoDamage, 1.f, 2000.f)) continue;
			if (ReadFloat(TEXT("DoubleFireDuration"), PlayerDoubleFireDuration, 1.f, 180.f)) continue;
			if (ReadFloat(TEXT("TargetCycleNearbyRange"), TargetCycleNearbyRange, 5000.f, 200000.f)) continue;
			if (ReadInt(TEXT("TargetCycleMinCount"), TargetCycleMinCount, 1, 32)) continue;
			if (ReadInt(TEXT("TargetCycleMaxCount"), TargetCycleMaxCount, 1, 64)) continue;
		}
		else if (Section.Equals(TEXT("Elevation"), ESearchCase::IgnoreCase))
		{
			if (ReadFloat(TEXT("PilotAltitude"), PilotAltitude, 200.f, 15000.f)) continue;
			if (ReadFloat(TEXT("PilotClimbRate"), PilotClimbRate, 500.f, 30000.f)) continue;
			if (Key.Equals(TEXT("AutoReturnToPlane"), ESearchCase::IgnoreCase))
			{
				bAutoReturnToPlane = Value.Equals(TEXT("true"), ESearchCase::IgnoreCase)
					|| Value.Equals(TEXT("1"), ESearchCase::IgnoreCase)
					|| Value.Equals(TEXT("yes"), ESearchCase::IgnoreCase);
				continue;
			}
			if (ReadFloat(TEXT("FormationAltitude"), FormationAltitude, 0.f, 10000.f)) continue;
			if (ReadFloat(TEXT("FriendlyElevationBias"), FriendlyElevationBias, -0.85f, 0.85f)) continue;
			if (ReadFloat(TEXT("EnemyElevationBias"), EnemyElevationBias, -0.85f, 0.85f)) continue;
			if (ReadFloat(TEXT("AIMinElevationSpanRatio"), AIMinElevationSpanRatio, 0.1f, 1.0f)) continue;
			if (ReadFloat(TEXT("AIVerticalMaxSpeed"), AIVerticalMaxSpeed, 100.f, 6000.f)) continue;
		}
		else if (Section.Equals(TEXT("Weapons"), ESearchCase::IgnoreCase))
		{
			if (ReadFloat(TEXT("TwinLaserDuration"), TwinLaserDuration, 4.f, 4.f)) continue;
			if (ReadFloat(TEXT("TwinLaserCooldown"), TwinLaserCooldown, 0.6f, 15.f)) continue;
			if (ReadFloat(TEXT("TwinLaserRange"), TwinLaserRange, 5000.f, 80000.f)) continue;
			if (ReadFloat(TEXT("TwinLaserTrackingDeg"), TwinLaserTrackingDeg, 0.f, 180.f)) continue;
			if (ReadFloat(TEXT("TwinLaserPilotDamage"), TwinLaserPilotDamage, 1.f, 500.f)) continue;
			if (ReadFloat(TEXT("TerranPulseSpeed"), TerranPulseSpeed, 1500.f, 40000.f)) continue;
			if (ReadFloat(TEXT("TerranSeekerSpeed"), TerranSeekerSpeed, 1500.f, 40000.f)) continue;
			if (ReadFloat(TEXT("KaturiSeekerSpeed"), KaturiSeekerSpeed, 1500.f, 40000.f)) continue;
			if (ReadFloat(TEXT("TerranRocketSpeed"), TerranRocketSpeed, 1500.f, 40000.f)) continue;
			if (ReadFloat(TEXT("KaturiRocketSpeed"), KaturiRocketSpeed, 1500.f, 40000.f)) continue;
			if (ReadFloat(TEXT("CapitalTurretSpeed"), CapitalTurretSpeed, 2000.f, 50000.f)) continue;
		}
		else if (Section.Equals(TEXT("Camera"), ESearchCase::IgnoreCase))
        {
            if (ReadFloat(TEXT("TacticalLookAhead"), TacticalLookAhead, 0.f, 2.f)) continue;
        }
        else if (Section.Equals(TEXT("Scale"), ESearchCase::IgnoreCase))
		{
			if (ReadFloat(TEXT("CapitalCompressStart"), CapitalCompressStart, 500.f, 20000.f)) continue;
			if (ReadFloat(TEXT("CapitalCompressSlope"), CapitalCompressSlope, 0.1f, 2.0f)) continue;
			if (ReadFloat(TEXT("GlobalShipScale"), GlobalShipScale, 0.2f, 3.0f)) continue;
		}
		else if (Section.Equals(TEXT("AI"), ESearchCase::IgnoreCase))
		{
			if (ReadFloat(TEXT("EnemyFireRateMultiplier"), EnemyFireRateMultiplier, 0.1f, 10.f)) continue;
			if (ReadFloat(TEXT("EnemyDamageMultiplier"), EnemyDamageMultiplier, 0.1f, 10.f)) continue;
			if (ReadFloat(TEXT("EnemySpeedMultiplier"), EnemySpeedMultiplier, 0.1f, 5.f)) continue;
			if (ReadFloat(TEXT("EnemyHealthMultiplier"), EnemyHealthMultiplier, 0.1f, 10.f)) continue;
			if (ReadFloat(TEXT("PilotDamageMultiplier"), PilotDamageMultiplier, 0.1f, 10.f)) continue;
			if (ReadFloat(TEXT("StandoffDistance"), StandoffDistance, 0.f, 15000.f)) continue;
			if (ReadFloat(TEXT("AllyFireRateMultiplier"), AllyFireRateMultiplier, 0.1f, 10.f)) continue;
			if (ReadFloat(TEXT("AllyDamageMultiplier"), AllyDamageMultiplier, 0.1f, 10.f)) continue;
			if (ReadFloat(TEXT("AllySpeedMultiplier"), AllySpeedMultiplier, 0.1f, 5.f)) continue;
			if (ReadFloat(TEXT("CarrierCraftSpeed"), CarrierCraftSpeed, 0.5f, 3.f)) continue;
			if (ReadFloat(TEXT("CarrierCraftFireRate"), CarrierCraftFireRate, 0.2f, 5.f)) continue;
			if (ReadFloat(TEXT("PartHealth"), PartHealth, 0.f, 1.f)) continue;
			if (ReadFloat(TEXT("PartFleetDamage"), PartFleetDamage, 0.f, 2.f)) continue;
			if (ReadFloat(TEXT("PartBreakDamage"), PartBreakDamage, 0.f, .2f)) continue;
			if (ReadFloat(TEXT("CapitalPushSpeed"), CapitalPushSpeed, 1.f, 5.f)) continue;
			if (ReadFloat(TEXT("CapitalPushDuration"), CapitalPushDuration, 0.f, 10.f)) continue;
			if (ReadFloat(TEXT("CapitalPushCooldown"), CapitalPushCooldown, 0.f, 120.f)) continue;
			if (ReadInt(TEXT("CarrierCraftCap"), CarrierCraftCap, 0, 64)) continue;
			if (ReadInt(TEXT("PilotAttackerBudget"), PilotAttackerBudget, 1, 200)) continue;
            if (ReadInt(TEXT("FactionShipCap"), FactionShipCap, 1, 128)) continue;
            if (ReadFloat(TEXT("CarrierLaunchInterval"), CarrierLaunchInterval, 2.f, 60.f)) continue;
			if (ReadFloat(TEXT("AIShieldRegenPerSec"), AIShieldRegenPerSec, 0.f, 200.f)) continue;
			if (ReadFloat(TEXT("AIShieldRegenDelay"), AIShieldRegenDelay, 0.f, 30.f)) continue;
		}
		else if (Section.Equals(TEXT("Campaign"), ESearchCase::IgnoreCase))
		{
			if (ReadFloat(TEXT("LateMissionSpawnScale"), LateMissionSpawnScale, 0.5f, 2.5f)) continue;
			if (ReadFloat(TEXT("LateMissionTrickleEdge"), LateMissionTrickleEdge, 34000.f, 150000.f)) continue;
			if (ReadFloat(TEXT("LateMissionTrickleMinPilotDist"), LateMissionTrickleMinPilotDist, 20000.f, 120000.f)) continue;
			if (ReadFloat(TEXT("PowerupDropChanceMultiplier"), PowerupDropChanceMultiplier, 0.f, 5.f)) continue;
		}
		else if (Section.Equals(TEXT("Thrusters"), ESearchCase::IgnoreCase))
		{
			if (ReadFloat(TEXT("StrafeNozzleShift"), StrafeNozzleShift, 0.f, 300.f)) continue;
			if (ReadFloat(TEXT("StrafePlumeDeflection"), StrafePlumeDeflection, 0.f, 1.2f)) continue;
			if (ReadFloat(TEXT("StrafeMainSideBoost"), StrafeMainSideBoost, 0.f, 2.0f)) continue;
			if (ReadFloat(TEXT("StrafeBankDeg"), StrafeBankDeg, 0.f, 45.f)) continue;
		}
		else if (Section.StartsWith(TEXT("Difficulty."), ESearchCase::IgnoreCase))
		{
			const FString LevelName = Section.Mid(11).TrimStartAndEnd();
			FDifficultyTuning* Level = nullptr;
			for (int32 I = 1; I < static_cast<int32>(EGameDifficulty::Count); ++I)
				if (LevelName.Equals(DifficultyName(static_cast<EGameDifficulty>(I)), ESearchCase::IgnoreCase)) Level = &Difficulties[I];
			if (Level)
			{
				if (ReadFloat(TEXT("EnemyHealth"), Level->EnemyHealth, 0.1f, 10.f)) continue;
				if (ReadFloat(TEXT("PilotDamage"), Level->PilotDamage, 0.1f, 10.f)) continue;
				if (ReadFloat(TEXT("EnemyFireRate"), Level->EnemyFireRate, 0.1f, 10.f)) continue;
				if (ReadFloat(TEXT("EnemySpeed"), Level->EnemySpeed, 0.1f, 5.f)) continue;
				if (ReadFloat(TEXT("PilotAttackers"), Level->PilotAttackers, 0.1f, 20.f)) continue;
				if (ReadFloat(TEXT("PlayerShieldRegen"), Level->PlayerShieldRegen, 0.f, 10.f)) continue;
				if (ReadFloat(TEXT("PowerupDrops"), Level->PowerupDrops, 0.f, 10.f)) continue;
			}
		}
		else if (Section.StartsWith(TEXT("Ship."), ESearchCase::IgnoreCase))
		{
			const FString ShipName = Section.Mid(5).TrimStartAndEnd().ToLower();
			if (ShipName.IsEmpty()) continue;
			FShipConfigOverride& Ov = ShipOverrides.FindOrAdd(FName(*ShipName));
			float Parsed = 0.f;
			if (!ParseFloatValue(Value, Parsed)) continue;

			if (Key.Equals(TEXT("MaxShield"), ESearchCase::IgnoreCase)) Ov.MaxShield = FMath::Clamp(Parsed, 0.f, 50000.f);
			else if (Key.Equals(TEXT("MaxHull"), ESearchCase::IgnoreCase)) Ov.MaxHull = FMath::Clamp(Parsed, 1.f, 50000.f);
			else if (Key.Equals(TEXT("MaxSpeed"), ESearchCase::IgnoreCase)) Ov.MaxSpeed = FMath::Clamp(Parsed, 0.f, 50000.f);
			else if (Key.Equals(TEXT("TurnRateDeg"), ESearchCase::IgnoreCase)) Ov.TurnRateDeg = FMath::Clamp(Parsed, 0.f, 720.f);
			else if (Key.Equals(TEXT("FireInterval"), ESearchCase::IgnoreCase)) Ov.FireInterval = FMath::Clamp(Parsed, 0.04f, 30.f);
			else if (Key.Equals(TEXT("FireRateMultiplier"), ESearchCase::IgnoreCase)) Ov.FireRateMultiplier = FMath::Clamp(Parsed, 0.1f, 20.f);
			else if (Key.Equals(TEXT("WeaponDamage"), ESearchCase::IgnoreCase)) Ov.WeaponDamage = FMath::Clamp(Parsed, 0.f, 5000.f);
			else if (Key.Equals(TEXT("WeaponRange"), ESearchCase::IgnoreCase)) Ov.WeaponRange = FMath::Clamp(Parsed, 1000.f, 150000.f);
			else if (Key.Equals(TEXT("ExplosionScale"), ESearchCase::IgnoreCase)) Ov.ExplosionScale = FMath::Clamp(Parsed, 0.1f, 20.f);
			else if (Key.Equals(TEXT("ContactDamage"), ESearchCase::IgnoreCase)) Ov.ContactDamage = FMath::Clamp(Parsed, 0.f, 5000.f);
			else if (Key.Equals(TEXT("CarrierReserve"), ESearchCase::IgnoreCase)) Ov.CarrierReserve = FMath::Clamp(Parsed, 0.0f, 100.0f);
            else if (Key.Equals(TEXT("CarrierBurst"), ESearchCase::IgnoreCase)) Ov.CarrierBurst = FMath::Clamp(Parsed, 1.0f, 8.0f);
            else if (Key.Equals(TEXT("CarrierActiveCap"), ESearchCase::IgnoreCase)) Ov.CarrierActiveCap = FMath::Clamp(Parsed, 1.0f, 24.0f);
            else if (Key.Equals(TEXT("CarrierStagger"), ESearchCase::IgnoreCase)) Ov.CarrierStagger = FMath::Clamp(Parsed, 0.1f, 2.0f);
            else if (Key.Equals(TEXT("CarrierCooldown"), ESearchCase::IgnoreCase)) Ov.CarrierCooldown = FMath::Clamp(Parsed, 2.0f, 60.0f);
            else if (Key.Equals(TEXT("ModelScale"), ESearchCase::IgnoreCase)) Ov.ModelScale = FMath::Clamp(Parsed, 0.15f, 4.0f);
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("SpaceFighterConfig: unknown key [%s] %s in %s"), *Section, *Key, *Path);
			}
			continue;
		}
		UE_LOG(LogTemp, Warning, TEXT("SpaceFighterConfig: unknown key [%s] %s in %s"), *Section, *Key, *Path);
	}

	if (TargetCycleMaxCount < TargetCycleMinCount)
	{
		TargetCycleMaxCount = TargetCycleMinCount;
	}
	LoadedPaths.Add(Path);
}

const TCHAR* FSpaceGameConfig::DifficultyName(EGameDifficulty Level)
{
	static const TCHAR* Names[] = {TEXT("EASY"), TEXT("NORMAL"), TEXT("HARD"), TEXT("NIGHTMARE")};
	static_assert(UE_ARRAY_COUNT(Names) == static_cast<int32>(EGameDifficulty::Count));
	return Names[FMath::Clamp(static_cast<int32>(Level), 0, static_cast<int32>(EGameDifficulty::Count) - 1)];
}

EGameDifficulty FSpaceGameConfig::GetSelectedDifficulty() { return SelectedDifficulty; }
void FSpaceGameConfig::SelectDifficulty(EGameDifficulty Level) { SelectedDifficulty = Level; }

void FSpaceGameConfig::ApplyDifficulty(EGameDifficulty Level)
{
	Difficulty = Level;
	const FDifficultyTuning& Tuning = Difficulties[static_cast<int32>(Level)];
	EnemyHealthMultiplier *= Tuning.EnemyHealth;
	PilotDamageMultiplier *= Tuning.PilotDamage;
	EnemyFireRateMultiplier *= Tuning.EnemyFireRate;
	EnemySpeedMultiplier *= Tuning.EnemySpeed;
	PilotAttackerBudget = FMath::Max(1, FMath::RoundToInt(PilotAttackerBudget * Tuning.PilotAttackers));
	PlayerShieldRegenPerSec *= Tuning.PlayerShieldRegen;
	PowerupDropChanceMultiplier *= Tuning.PowerupDrops;
}

const FSpaceGameConfig& FSpaceGameConfig::Get()
{
	if (!bConfigLoaded)
	{
		Reload();
	}
	return ActiveConfig;
}

void FSpaceGameConfig::Reload()
{
	ActiveConfig = FSpaceGameConfig();
	LoadedPaths.Reset();
	bConfigLoaded = true;

	const bool bSelfReview = FParse::Param(FCommandLine::Get(), TEXT("SelfReview"));

	TArray<FString> Candidates;
	Candidates.Add(FPaths::ConvertRelativePathToFull(FPaths::ProjectConfigDir() / TEXT("SpaceFighterConfig.ini")));
	if (!bSelfReview)
	{
		Candidates.Add(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Config") / TEXT("SpaceFighterConfig.ini")));
		Candidates.Add(FPaths::ConvertRelativePathToFull(FPaths::RootDir() / TEXT("SpaceFighterConfig.ini")));
		Candidates.Add(FPaths::ConvertRelativePathToFull(FPaths::LaunchDir() / TEXT("SpaceFighterConfig.ini")));
	}

	TSet<FString> Seen;
	for (FString& Path : Candidates)
	{
		FPaths::NormalizeFilename(Path);
		const FString Key = Path.ToLower();
		if (Seen.Contains(Key)) continue;
		Seen.Add(Key);
		if (IFileManager::Get().FileExists(*Path))
		{
			ActiveConfig.ApplyFile(Path);
		}
	}

	ActiveConfig.ApplyDifficulty(SelectedDifficulty);
	FShipCatalog::RefreshFromConfig();
	UE_LOG(LogTemp, Display, TEXT("SpaceFighterConfig loaded (%d file(s), %d ship override section(s), difficulty %s)"),
		LoadedPaths.Num(), ActiveConfig.ShipOverrides.Num(), DifficultyName(ActiveConfig.Difficulty));
}

void FSpaceGameConfig::ApplyShipOverrides(TArray<FShipSpec>& Specs)
{
	const FSpaceGameConfig& Cfg = Get();
	for (FShipSpec& Spec : Specs)
	{
		if (const FShipConfigOverride* Ov = Cfg.ShipOverrides.Find(Spec.Key))
		{
			if (Ov->MaxShield.IsSet()) Spec.MaxShield = Ov->MaxShield.GetValue();
			if (Ov->MaxHull.IsSet()) Spec.MaxHull = Ov->MaxHull.GetValue();
			if (Ov->MaxSpeed.IsSet()) Spec.MaxSpeed = Ov->MaxSpeed.GetValue();
			if (Ov->TurnRateDeg.IsSet()) Spec.TurnRateDeg = Ov->TurnRateDeg.GetValue();
			if (Ov->FireInterval.IsSet()) Spec.FireInterval = Ov->FireInterval.GetValue();
			if (Ov->FireRateMultiplier.IsSet()) Spec.FireInterval = FMath::Max(0.04f, Spec.FireInterval / Ov->FireRateMultiplier.GetValue());
			if (Ov->WeaponDamage.IsSet()) Spec.WeaponDamage = Ov->WeaponDamage.GetValue();
			if (Ov->WeaponRange.IsSet()) Spec.WeaponRange = Ov->WeaponRange.GetValue();
			if (Ov->ExplosionScale.IsSet()) Spec.ExplosionScale = Ov->ExplosionScale.GetValue();
			if (Ov->ContactDamage.IsSet()) Spec.ContactDamage = Ov->ContactDamage.GetValue();
			if (Ov->CarrierReserve.IsSet()) Spec.Carrier.Reserve = Ov->CarrierReserve.GetValue();
            if (Ov->CarrierBurst.IsSet()) Spec.Carrier.Burst = Ov->CarrierBurst.GetValue();
            if (Ov->CarrierActiveCap.IsSet()) Spec.Carrier.ActiveCap = Ov->CarrierActiveCap.GetValue();
            if (Ov->CarrierStagger.IsSet()) Spec.Carrier.Stagger = Ov->CarrierStagger.GetValue();
            if (Ov->CarrierCooldown.IsSet()) Spec.Carrier.Cooldown = Ov->CarrierCooldown.GetValue();
            if (Ov->ModelScale.IsSet()) Spec.ModelScale = Ov->ModelScale.GetValue();
		}
	}
}

TArray<FString> FSpaceGameConfig::GetLoadedConfigPaths()
{
	if (!bConfigLoaded) Reload();
	return LoadedPaths;
}
