#pragma once

#include "CoreMinimal.h"
#include "ShipCatalog.h"
#include "Subsystems/WorldSubsystem.h"
#include "CombatRegistry.generated.h"

class AAIShip;
class AFighterProjectile;
class ASpacePowerup;
class ASolidRock;

/**
 * Per-world flat registry and lazy 2D spatial hash grid for ships, hostile
 * projectiles, and powerups. Eliminates O(N^2) TActorIterator scans in large
 * 50-90+ ship fleet battles (M11-M12).
 */
UCLASS()
class SPACEFIGHTER_API UCombatRegistrySubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static UCombatRegistrySubsystem* Get(const UWorld* World);

	void RegisterShip(AAIShip* Ship);
	void UnregisterShip(AAIShip* Ship);

	const TArray<TWeakObjectPtr<AFighterProjectile>>& GetBeams() const { return Beams; }
    void RegisterBeam(AFighterProjectile* Beam);
    void RegisterHostileRound(AFighterProjectile* Round);
	void UnregisterHostileRound(AFighterProjectile* Round);

	void RegisterPowerup(ASpacePowerup* Pickup);
	void UnregisterPowerup(ASpacePowerup* Pickup);

	const TArray<TWeakObjectPtr<AAIShip>>& GetAllShips() const { return AllShips; }
	const TArray<TWeakObjectPtr<AAIShip>>& GetFactionShips(EShipFaction Faction) const
	{
		return Sides[int32(Faction)];
	}
	const TArray<TWeakObjectPtr<AAIShip>>& GetEnemies(EShipFaction Faction) const { return Enemies[int32(Faction)]; }
	const TArray<TWeakObjectPtr<AFighterProjectile>>& GetHostileRounds() const { return HostileRounds; }
	const TArray<TWeakObjectPtr<ASpacePowerup>>& GetPowerups() const { return Powerups; }

	void RegisterRock(ASolidRock* Rock);
	void UnregisterRock(ASolidRock* Rock);
	const TArray<TWeakObjectPtr<ASolidRock>>& GetRocks() const { return Rocks; }

	int32 CountAliveFaction(EShipFaction Faction, bool bIgnoreCutscene = true) const;

	void QueryShipsNear(const FVector& Pos, float Radius, TArray<AAIShip*>& OutShips);
	void QueryHostileRoundsInSegment(const FVector& A, const FVector& B, float Padding,
	                                 TArray<AFighterProjectile*>& OutRounds);

private:
	static int64 CellKey(int32 CX, int32 CY)
	{
		return (static_cast<int64>(CX) << 32) ^ static_cast<uint32>(CY);
	}

	void EnsureShipGrid();
	void EnsureRoundGrid();

	static constexpr float ShipCellSize = 4000.f;
	static constexpr float RoundCellSize = 2500.f;

	TArray<TWeakObjectPtr<AAIShip>> AllShips;
	TArray<TWeakObjectPtr<AAIShip>> Sides[Factions::Count], Enemies[Factions::Count];
	TArray<TWeakObjectPtr<AFighterProjectile>> HostileRounds;
    TArray<TWeakObjectPtr<AFighterProjectile>> Beams;
	TArray<TWeakObjectPtr<ASpacePowerup>> Powerups;
	TArray<TWeakObjectPtr<ASolidRock>> Rocks;

	TMap<int64, TArray<AAIShip*>> ShipGrid;
	TMap<int64, TArray<AFighterProjectile*>> RoundGrid;
	uint64 ShipGridFrame = 0;
	uint64 RoundGridFrame = 0;
};
