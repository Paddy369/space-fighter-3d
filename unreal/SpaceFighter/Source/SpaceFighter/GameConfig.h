#pragma once

#include "CoreMinimal.h"
#include "ShipCatalog.h"

struct FShipConfigOverride
{
	TOptional<float> MaxShield;
	TOptional<float> MaxHull;
	TOptional<float> MaxSpeed;
	TOptional<float> TurnRateDeg;
	TOptional<float> FireInterval;
	TOptional<float> FireRateMultiplier;
	TOptional<float> WeaponDamage;
	TOptional<float> WeaponRange;
	TOptional<float> ExplosionScale;
	TOptional<float> ContactDamage;
	TOptional<float> ModelScale;
    TOptional<float> CarrierReserve;
    TOptional<float> CarrierBurst;
    TOptional<float> CarrierActiveCap;
    TOptional<float> CarrierStagger;
    TOptional<float> CarrierCooldown;
};

// Easy is the plain [Player]/[AI] balance. The harder levels scale it.
enum class EGameDifficulty : uint8 { Easy, Normal, Hard, Nightmare, Count };

// Multipliers from a [Difficulty.<level>] section.
struct FDifficultyTuning
{
	float EnemyHealth = 1.f;
	float PilotDamage = 1.f; // Hits on the pilot only, so the fleet battle stays winnable.
	float EnemyFireRate = 1.f;
	float EnemySpeed = 1.f;
	float PilotAttackers = 1.f;
	float PlayerShieldRegen = 1.f;
	float PowerupDrops = 1.f;
};

struct SPACEFIGHTER_API FSpaceGameConfig
{
	// [Player] flight dynamics
	float PlayerMaxSpeed = 9000.f;
	float PlayerThrustAcceleration = 28500.0f;
	float PlayerStrafeAcceleration = 23500.0f;
	float PlayerBoostMultiplier = 1.60f;
	float PlayerPassiveDrag = 2.15f;
	float PlayerBrakeDrag = 7.20f;
	float PlayerYawRateDeg = 165.f;
	float PlayerTurnGrip = 0.65f;
	float PlayerNoseClimb = 1.5f;
	float PlayerFlipDuration = 0.95f;
	float PlayerFlipCooldown = 2.5f;
	float PlayerBoostDrainPerSec = 30.f;
	float PlayerBoostRegenPerSec = 26.f;
	float PlayerBoostRegenDelay = 0.85f;

	// [Player] combat & targeting
	float PlayerMaxShield = 260.f;
	float PlayerMaxHull = 200.f;
	float PlayerShieldRegenPerSec = 34.f;
	float PlayerShieldRegenDelay = 3.6f;
	float PlayerFireCooldown = 0.14f;
	// Pulse gun heat, 0-1. Letting go above HeatVent vents it all and charges the next shots.
	float PlayerHeatPerShot = 0.028f;
	float PlayerHeatCooling = 0.6f;
	float PlayerHeatVent = 0.68f;
	float PlayerOverheatRate = 0.6f;
	float PlayerVentDamage = 1.35f;
	float PlayerVentShots = 14.f;
	float PlayerSalvoCooldown = 1.15f;
	float PlayerProjectileSpeed = 30000.0f;
	float PlayerPrimaryDamage = 26.f;
	float PlayerBeamDamage = 42.f;
	float PlayerBoltDamage = 56.f;
	float PlayerRocketDamage = 72.f;
	float PlayerSalvoDamage = 72.f;
	float PlayerDoubleFireDuration = 20.f;
	float TargetCycleNearbyRange = 45600.0f;
	int32 TargetCycleMinCount = 6;
	int32 TargetCycleMaxCount = 8;

	// [Elevation] vertical evasion & formation Z-spacing
	float PilotAltitude = 4500.f;
	float PilotClimbRate = 6600.f;
	bool bAutoReturnToPlane = false;
	float FormationAltitude = 3000.f;
	float FriendlyElevationBias = -0.30f;
	float EnemyElevationBias = 0.30f;
	float AIMinElevationSpanRatio = 0.50f;
	float AIVerticalMaxSpeed = 1600.f;

	// [Weapons]
	float TwinLaserDuration = 4.0f;
	float TwinLaserCooldown = 2.0f;
	float TwinLaserRange = 45900.0f;
	float TwinLaserTrackingDeg = 14.f;
	float TwinLaserPilotDamage = 42.f;
	float TerranPulseSpeed = 10062.5f;
	float TerranSeekerSpeed = 8625.0f;
	float KaturiSeekerSpeed = 12937.5f;
	float TerranRocketSpeed = 10062.5f;
	float KaturiRocketSpeed = 11500.0f;
	float CapitalTurretSpeed = 17250.0f;

	// [Scale]
	float CapitalCompressStart = 3000.f;
	float CapitalCompressSlope = 0.48f;
	float GlobalShipScale = 1.0f;

	// [AI]
	float EnemyFireRateMultiplier = 1.15f;
	float EnemyDamageMultiplier = 1.0f;
	float EnemySpeedMultiplier = 1.0f;
	float EnemyHealthMultiplier = 1.0f;
	float PilotDamageMultiplier = 1.0f;
	float AllyFireRateMultiplier = 1.15f;
	float AllyDamageMultiplier = 1.0f;
	float AllySpeedMultiplier = 1.0f;
	float TacticalLookAhead = 1.f;
    float CarrierLaunchInterval = 0.f;
    int32 CarrierCraftCap = 24;
    int32 PilotAttackerBudget = 10;
    float StandoffDistance = 9000.f;
    float CarrierCraftSpeed = 1.25f;
    float CarrierCraftFireRate = 1.2f;
    float PartHealth = .09f;
    float PartFleetDamage = .5f;
    float PartBreakDamage = .04f;
    float CapitalPushSpeed = 2.2f;
    float CapitalPushDuration = 2.5f;
    float CapitalPushCooldown = 13.f;
    int32 FactionShipCap = 64;
	float AIShieldRegenPerSec = 10.f;
	float AIShieldRegenDelay = 5.5f;

	// [Campaign]
	float LateMissionSpawnScale = 1.0f;
	float LateMissionTrickleEdge = 64000.f;
	float LateMissionTrickleMinPilotDist = 48000.f;
	float PowerupDropChanceMultiplier = 1.0f;

	// [Thrusters]
	float StrafeNozzleShift = 55.f;
	float StrafePlumeDeflection = 0.42f;
	float StrafeMainSideBoost = 0.45f;
	float StrafeBankDeg = 16.f;

	// [Ship.<key>] per-ship overrides
	TMap<FName, FShipConfigOverride> ShipOverrides;

	// [Difficulty.<level>] multipliers, and the level this config was loaded with
	FDifficultyTuning Difficulties[static_cast<int32>(EGameDifficulty::Count)] = {
		{},
		{1.10f, 1.25f, 1.05f, 1.03f, 1.3f, .85f, .90f},
		{1.20f, 1.50f, 1.10f, 1.06f, 1.6f, .70f, .75f},
		{1.30f, 1.80f, 1.20f, 1.10f, 2.0f, .55f, .60f},
	};
	EGameDifficulty Difficulty = EGameDifficulty::Easy;

	static const TCHAR* DifficultyName(EGameDifficulty Level);
	static EGameDifficulty GetSelectedDifficulty();
	// Takes effect on the next Reload, so a battle in progress keeps its level.
	static void SelectDifficulty(EGameDifficulty Level);

	static const FSpaceGameConfig& Get();
	static void Reload();
	static void ApplyShipOverrides(TArray<FShipSpec>& Specs);
	static TArray<FString> GetLoadedConfigPaths();

private:
	void ApplyFile(const FString& Path);
	void ApplyDifficulty(EGameDifficulty Level);
};
