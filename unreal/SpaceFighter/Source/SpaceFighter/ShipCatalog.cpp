#include "ShipCatalog.h"

namespace
{
	FShipSpec MakeSpec(
		const TCHAR* Key,
		const TCHAR* DisplayName,
		const TCHAR* Folder,
		const TCHAR* Asset,
		EShipFaction Faction,
		float MaxShield,
		float MaxHull,
		float MaxSpeed,
		float TurnRateDeg,
		float FireInterval,
		float WeaponDamage,
		float WeaponRange,
		float ExplosionScale,
		bool bIsRammer = false)
	{
		FShipSpec S;
		S.Key = FName(Key);
		S.DisplayName = DisplayName;
		S.MeshPath = FString::Printf(
			TEXT("/Game/Generated/Ships/%s/%s/StaticMeshes/%s.%s"),
			Folder, Asset, Asset, Asset);
		S.Faction = Faction;
		S.MaxShield = MaxShield;
		S.MaxHull = MaxHull;
		S.MaxSpeed = MaxSpeed;
		S.TurnRateDeg = TurnRateDeg;
		S.FireInterval = FireInterval;
		S.WeaponDamage = WeaponDamage;
		S.WeaponRange = WeaponRange;
		S.ExplosionScale = ExplosionScale;
		S.bIsRammer = bIsRammer;
		return S;
	}
}

const TArray<FShipSpec>& FShipCatalog::GetAll()
{
	static const TArray<FShipSpec> Specs = {
		// Katuri Empire (13 vessels including Citadel & Starbase 69)
		MakeSpec(TEXT("vesper"),    TEXT("Katuri Vesper"),    TEXT("Katuri_Vesper"),    TEXT("SM_Katuri_Vesper"),    EShipFaction::Katuri, 260.f, 200.f, 3600.f, 140.f, 0.14f, 24.f, 30000.f, 1.4f),
		MakeSpec(TEXT("mite"),      TEXT("Katuri Mite"),      TEXT("Katuri_Mite"),      TEXT("SM_Katuri_Mite"),      EShipFaction::Katuri,  40.f,  50.f, 1950.f,  95.f, 0.85f,  9.f, 18000.f, 0.95f),
		MakeSpec(TEXT("nymph"),     TEXT("Katuri Nymph"),     TEXT("Katuri_Nymph"),     TEXT("SM_Katuri_Nymph"),     EShipFaction::Katuri,  55.f,  65.f, 1750.f,  85.f, 1.10f,  8.f, 16000.f, 1.0f),
		MakeSpec(TEXT("wasp"),      TEXT("Katuri Wasp"),      TEXT("Katuri_Wasp"),      TEXT("SM_Katuri_Wasp"),      EShipFaction::Katuri,  45.f,  60.f, 3600.f, 125.f, 2.00f,  0.f,  5000.f, 2.8f, true),
		MakeSpec(TEXT("scarab"),    TEXT("Katuri Scarab"),    TEXT("Katuri_Scarab"),    TEXT("SM_Katuri_Scarab"),    EShipFaction::Katuri, 130.f, 130.f, 1650.f,  82.f, 0.78f, 14.f, 20000.f, 1.25f),
		MakeSpec(TEXT("talon"),     TEXT("Katuri Talon"),     TEXT("Katuri_Talon"),     TEXT("SM_Katuri_Talon"),     EShipFaction::Katuri, 105.f, 115.f, 1600.f,  78.f, 0.74f, 15.f, 21000.f, 1.4f),
		MakeSpec(TEXT("sickle"),    TEXT("Katuri Sickle"),    TEXT("Katuri_Sickle"),    TEXT("SM_Katuri_Sickle"),    EShipFaction::Katuri, 190.f, 210.f, 1450.f,  70.f, 0.72f, 18.f, 22000.f, 1.65f),
		MakeSpec(TEXT("manta"),     TEXT("Katuri Manta"),     TEXT("Katuri_Manta"),     TEXT("SM_Katuri_Manta"),     EShipFaction::Katuri, 380.f, 440.f,  950.f,  36.f, 0.62f, 24.f, 26000.f, 3.6f),
		MakeSpec(TEXT("nautilus"),  TEXT("Katuri Nautilus"),  TEXT("Katuri_Nautilus"),  TEXT("SM_Katuri_Nautilus"),  EShipFaction::Katuri, 440.f, 500.f,  900.f,  34.f, 0.58f, 26.f, 28000.f, 3.8f),
		MakeSpec(TEXT("calyx"),     TEXT("Katuri Calyx"),     TEXT("Katuri_Calyx"),     TEXT("SM_Katuri_Calyx"),     EShipFaction::Katuri, 520.f, 600.f,  780.f,  24.f, 0.90f, 20.f, 27000.f, 4.4f),
		MakeSpec(TEXT("citadel"),   TEXT("Katuri Citadel"),   TEXT("Katuri_Citadel"),   TEXT("SM_Katuri_Citadel"),   EShipFaction::Katuri, 550.f, 750.f,    0.f,   0.f, 0.65f, 18.f, 30000.f, 5.2f),
		MakeSpec(TEXT("chrysalis"), TEXT("Katuri Chrysalis"), TEXT("Katuri_Chrysalis"), TEXT("SM_Katuri_Chrysalis"), EShipFaction::Katuri, 680.f, 820.f,  680.f,  18.f, 0.95f, 22.f, 28000.f, 5.4f),
		MakeSpec(TEXT("starbase"),  TEXT("Katuri Starbase 69"), TEXT("Katuri_Starbase"),  TEXT("SM_Katuri_Starbase"),  EShipFaction::Katuri, 1400.f, 2200.f,    0.f,   0.f, 0.52f, 24.f, 36000.f, 7.5f),

		// Terran United Fleet (14 vessels including Outpost & Earth Starbase)
		MakeSpec(TEXT("hornet"),    TEXT("Terran Hornet"),    TEXT("Terran_Hornet"),    TEXT("SM_Terran_Hornet"),    EShipFaction::Terran,  55.f,  75.f, 1650.f,  82.f, 0.88f, 10.f, 20000.f, 1.05f),
		MakeSpec(TEXT("petrel"),    TEXT("Terran Petrel"),    TEXT("Terran_Petrel"),    TEXT("SM_Terran_Petrel"),    EShipFaction::Terran,  35.f,  45.f, 1550.f,  72.f, 1.25f,  6.f, 16000.f, 0.9f),
		MakeSpec(TEXT("kestrel"),   TEXT("Terran Kestrel"),   TEXT("Terran_Kestrel"),   TEXT("SM_Terran_Kestrel"),   EShipFaction::Terran,  45.f,  60.f, 1850.f,  92.f, 0.92f,  9.f, 20000.f, 1.05f),
		MakeSpec(TEXT("dart"),      TEXT("Terran Dart"),      TEXT("Terran_Dart"),      TEXT("SM_Terran_Dart"),      EShipFaction::Terran,  35.f,  45.f, 2050.f,  98.f, 0.96f,  8.f, 19000.f, 0.95f),
		MakeSpec(TEXT("corsair"),   TEXT("Terran Corsair"),   TEXT("Terran_Corsair"),   TEXT("SM_Terran_Corsair"),   EShipFaction::Terran,  75.f,  95.f, 1520.f,  76.f, 0.72f, 13.f, 22000.f, 1.3f),
		MakeSpec(TEXT("anvil"),     TEXT("Terran Anvil"),     TEXT("Terran_Anvil"),     TEXT("SM_Terran_Anvil"),     EShipFaction::Terran, 105.f, 135.f, 1280.f,  58.f, 0.68f, 16.f, 23000.f, 1.5f),
		MakeSpec(TEXT("bulwark"),   TEXT("Terran Bulwark"),   TEXT("Terran_Bulwark"),   TEXT("SM_Terran_Bulwark"),   EShipFaction::Terran, 130.f, 155.f, 1320.f,  62.f, 0.70f, 15.f, 22000.f, 1.6f),
		MakeSpec(TEXT("atlas"),     TEXT("Terran Atlas"),     TEXT("Terran_Atlas"),     TEXT("SM_Terran_Atlas"),     EShipFaction::Terran,  85.f, 120.f, 1150.f,  44.f, 1.20f,  8.f, 18000.f, 1.65f),
		MakeSpec(TEXT("halberd"),   TEXT("Terran Halberd"),   TEXT("Terran_Halberd"),   TEXT("SM_Terran_Halberd"),   EShipFaction::Terran, 240.f, 290.f,  980.f,  36.f, 0.65f, 18.f, 26000.f, 2.9f),
		MakeSpec(TEXT("lancer"),    TEXT("Terran Lancer"),    TEXT("Terran_Lancer"),    TEXT("SM_Terran_Lancer"),    EShipFaction::Terran, 310.f, 380.f,  880.f,  32.f, 0.60f, 22.f, 28000.f, 3.5f),
		MakeSpec(TEXT("bastion"),   TEXT("Terran Bastion"),   TEXT("Terran_Bastion"),   TEXT("SM_Terran_Bastion"),   EShipFaction::Terran, 480.f, 580.f,  720.f,  22.f, 0.55f, 28.f, 30000.f, 4.9f),
		MakeSpec(TEXT("haven"),     TEXT("Terran Haven"),     TEXT("Terran_Haven"),     TEXT("SM_Terran_Haven"),     EShipFaction::Terran, 560.f, 700.f,  650.f,  18.f, 0.78f, 24.f, 29000.f, 5.2f),
		MakeSpec(TEXT("outpost"),   TEXT("Terran Outpost"),   TEXT("Terran_Outpost"),   TEXT("SM_Terran_Outpost"),   EShipFaction::Terran, 900.f,1400.f,    0.f,   0.f, 0.55f, 22.f, 34000.f, 6.5f),
		MakeSpec(TEXT("fortress"),  TEXT("Terran Earth Starbase"), TEXT("Terran_Fortress"), TEXT("SM_Terran_Fortress"), EShipFaction::Terran, 1800.f, 3000.f, 0.f, 0.f, 0.48f, 28.f, 38000.f, 8.5f),
	};
	return Specs;
}

const FShipSpec* FShipCatalog::Find(FName Key)
{
	for (const FShipSpec& Spec : GetAll())
	{
		if (Spec.Key == Key)
		{
			return &Spec;
		}
	}
	return nullptr;
}

int32 FShipCatalog::IndexOf(FName Key)
{
	const TArray<FShipSpec>& All = GetAll();
	for (int32 i = 0; i < All.Num(); ++i)
	{
		if (All[i].Key == Key)
		{
			return i;
		}
	}
	return 0;
}

FLinearColor FShipCatalog::FactionAccent(EShipFaction Faction)
{
	return Faction == EShipFaction::Katuri
		? FLinearColor(0.24f, 0.96f, 0.88f)
		: FLinearColor(1.0f, 0.58f, 0.24f);
}

FLinearColor FShipCatalog::FactionBolt(EShipFaction Faction)
{
	return Faction == EShipFaction::Katuri
		? FLinearColor(0.28f, 0.98f, 0.88f)
		: FLinearColor(1.0f, 0.52f, 0.20f);
}
