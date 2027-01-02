#include "CombatRegistry.h"

#include "AIShip.h"
#include "Engine/World.h"
#include "FighterProjectile.h"
#include "SolidRocks.h"
#include "SpacePowerup.h"

UCombatRegistrySubsystem* UCombatRegistrySubsystem::Get(const UWorld* World)
{
	return World ? World->GetSubsystem<UCombatRegistrySubsystem>() : nullptr;
}

void UCombatRegistrySubsystem::RegisterShip(AAIShip* Ship)
{
	if (!Ship) return;
	const TWeakObjectPtr<AAIShip> Weak(Ship);
	AllShips.AddUnique(Weak);
	for (const EShipFaction Side : Factions::All)
	{
		Sides[int32(Side)].RemoveSingleSwap(Weak);
		Enemies[int32(Side)].RemoveSingleSwap(Weak);
		(Side == Ship->Faction ? Sides : Enemies)[int32(Side)].Add(Weak);
	}
	ShipGridFrame = 0;
}

void UCombatRegistrySubsystem::UnregisterShip(AAIShip* Ship)
{
	if (!Ship) return;
	const TWeakObjectPtr<AAIShip> Weak(Ship);
	AllShips.RemoveSingleSwap(Weak);
	for (auto& Side : Sides) Side.RemoveSingleSwap(Weak);
	for (auto& Side : Enemies) Side.RemoveSingleSwap(Weak);
	ShipGridFrame = 0;
}

void UCombatRegistrySubsystem::RegisterBeam(AFighterProjectile* Beam)
{
    Beams.AddUnique(Beam);
}

void UCombatRegistrySubsystem::RegisterHostileRound(AFighterProjectile* Round)
{
	if (!Round) return;
	HostileRounds.AddUnique(Round);
	RoundGridFrame = 0;
}

void UCombatRegistrySubsystem::UnregisterHostileRound(AFighterProjectile* Round)
{
	if (!Round) return;
	HostileRounds.RemoveSingleSwap(Round);
    Beams.RemoveSingleSwap(Round);
	RoundGridFrame = 0;
}

void UCombatRegistrySubsystem::RegisterPowerup(ASpacePowerup* Pickup)
{
	if (!Pickup) return;
	Powerups.AddUnique(Pickup);
}

void UCombatRegistrySubsystem::UnregisterPowerup(ASpacePowerup* Pickup)
{
	if (!Pickup) return;
	Powerups.RemoveSingleSwap(Pickup);
}

void UCombatRegistrySubsystem::RegisterRock(ASolidRock* Rock)
{
	Rocks.AddUnique(Rock);
}

void UCombatRegistrySubsystem::UnregisterRock(ASolidRock* Rock)
{
	Rocks.Remove(Rock);
}

int32 UCombatRegistrySubsystem::CountAliveFaction(EShipFaction Faction, bool bIgnoreCutscene) const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<AAIShip>& Ptr : GetFactionShips(Faction))
	{
		if (const AAIShip* Ship = Ptr.Get())
		{
			if (!Ship->bDestroyed && !Ship->bEscaped && (!bIgnoreCutscene || !Ship->bCutsceneShip))
			{
				++Count;
			}
		}
	}
	return Count;
}

void UCombatRegistrySubsystem::EnsureShipGrid()
{
	if (ShipGridFrame == GFrameCounter && GFrameCounter != 0) return;
	ShipGridFrame = GFrameCounter;
	ShipGrid.Reset();

	for (int32 I = AllShips.Num() - 1; I >= 0; --I)
	{
		AAIShip* Ship = AllShips[I].Get();
		if (!IsValid(Ship))
		{
			AllShips.RemoveAtSwap(I, 1, EAllowShrinking::No);
			continue;
		}
		if (Ship->bDestroyed || Ship->bEscaped || Ship->bArriving) continue;
		const FVector Loc = Ship->GetActorLocation();
		const int32 CX = FMath::FloorToInt(Loc.X / ShipCellSize);
		const int32 CY = FMath::FloorToInt(Loc.Y / ShipCellSize);
		ShipGrid.FindOrAdd(CellKey(CX, CY)).Add(Ship);
	}
}

void UCombatRegistrySubsystem::EnsureRoundGrid()
{
	if (RoundGridFrame == GFrameCounter && GFrameCounter != 0) return;
	RoundGridFrame = GFrameCounter;
	RoundGrid.Reset();

	for (int32 I = HostileRounds.Num() - 1; I >= 0; --I)
	{
		AFighterProjectile* Round = HostileRounds[I].Get();
		if (!IsValid(Round) || Round->IsConsumed())
		{
			HostileRounds.RemoveAtSwap(I, 1, EAllowShrinking::No);
			continue;
		}
		const FVector Cur = Round->GetActorLocation();
		const FVector Prev = Round->GetPrevLocation();
		const int32 MinX = FMath::FloorToInt(FMath::Min(Cur.X, Prev.X) / RoundCellSize);
		const int32 MaxX = FMath::FloorToInt(FMath::Max(Cur.X, Prev.X) / RoundCellSize);
		const int32 MinY = FMath::FloorToInt(FMath::Min(Cur.Y, Prev.Y) / RoundCellSize);
		const int32 MaxY = FMath::FloorToInt(FMath::Max(Cur.Y, Prev.Y) / RoundCellSize);
		for (int32 CX = MinX; CX <= MaxX; ++CX)
		{
			for (int32 CY = MinY; CY <= MaxY; ++CY)
			{
				RoundGrid.FindOrAdd(CellKey(CX, CY)).Add(Round);
			}
		}
	}
}

void UCombatRegistrySubsystem::QueryShipsNear(const FVector& Pos, float Radius, TArray<AAIShip*>& OutShips)
{
	OutShips.Reset();
	EnsureShipGrid();
	const int32 MinX = FMath::FloorToInt((Pos.X - Radius) / ShipCellSize);
	const int32 MaxX = FMath::FloorToInt((Pos.X + Radius) / ShipCellSize);
	const int32 MinY = FMath::FloorToInt((Pos.Y - Radius) / ShipCellSize);
	const int32 MaxY = FMath::FloorToInt((Pos.Y + Radius) / ShipCellSize);

	for (int32 CX = MinX; CX <= MaxX; ++CX)
	{
		for (int32 CY = MinY; CY <= MaxY; ++CY)
		{
			if (const TArray<AAIShip*>* Bucket = ShipGrid.Find(CellKey(CX, CY)))
			{
				OutShips.Append(*Bucket);
			}
		}
	}
}

void UCombatRegistrySubsystem::QueryHostileRoundsInSegment(const FVector& A, const FVector& B, float Padding,
                                                           TArray<AFighterProjectile*>& OutRounds)
{
	OutRounds.Reset();
	EnsureRoundGrid();
	const int32 MinX = FMath::FloorToInt((FMath::Min(A.X, B.X) - Padding) / RoundCellSize);
	const int32 MaxX = FMath::FloorToInt((FMath::Max(A.X, B.X) + Padding) / RoundCellSize);
	const int32 MinY = FMath::FloorToInt((FMath::Min(A.Y, B.Y) - Padding) / RoundCellSize);
	const int32 MaxY = FMath::FloorToInt((FMath::Max(A.Y, B.Y) + Padding) / RoundCellSize);

	for (int32 CX = MinX; CX <= MaxX; ++CX)
	{
		for (int32 CY = MinY; CY <= MaxY; ++CY)
		{
			if (const TArray<AFighterProjectile*>* Bucket = RoundGrid.Find(CellKey(CX, CY)))
			{
				for (AFighterProjectile* Round : *Bucket)
				{
					OutRounds.AddUnique(Round);
				}
			}
		}
	}
}
