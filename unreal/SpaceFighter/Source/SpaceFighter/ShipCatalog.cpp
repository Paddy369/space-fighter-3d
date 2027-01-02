#include "ShipCatalog.h"
#include "FlightCombat.h"
#include "GameConfig.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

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
		float ContactDamage = 30.f,
		bool bIsRammer = false,
		float ModelScale = 1.0f)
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
		S.ContactDamage = ContactDamage;
		S.bIsRammer = bIsRammer;
		S.ModelScale = ModelScale;
        using Role = EAITacticalRole;
        const FName K = S.Key;
        if (MaxSpeed <= 1.f) S.Role = Role::Station;
        else if (bIsRammer) S.Role = Role::Rammer;
        else if (K == "nymph" || K == "petrel" || K == "atlas" || K == "samara" || K == "galena" || K == "lumen") S.Role = Role::Transport;
        else if (K == "corsair" || K == "sickle" || K == "thistle" || K == "beryl" || K == "halo" || K == "eclipse") S.Role = Role::StrikeFighter;
        else if (K == "anvil" || K == "talon" || K == "bulwark" || K == "foxglove" || K == "jasper" || K == "scepter") S.Role = Role::Bomber;
        else if (K == "halberd" || K == "lancer" || K == "willow" || K == "yew" || K == "obsidian" || K == "basalt" || K == "obelisk") S.Role = Role::EscortScreen;
        else if (K == "twinboom" || K == "briar" || K == "garnet") S.Role = Role::LaserKiter;
        else if (K == "bastion" || K == "nautilus" || K == "manta" || K == "hemlock" || K == "onyx" || K == "corona" || K == "zenith") S.Role = Role::CapitalLine;
        else if (K == "calyx" || K == "chrysalis" || K == "haven" || K == "lotus" || K == "geode" || K == "solstice") S.Role = Role::Carrier;

        if (K == "calyx") S.Carrier = {12,2,6,.35f,9.5f,"mite","scarab","scarab",.65f,.35f};
        if (K == "chrysalis") S.Carrier = {24,4,8,.28f,10.5f,"mite","scarab","talon",.50f,.35f};
        if (K == "haven") S.Carrier = {18,3,7,.45f,10.f,"dart","kestrel","hornet",.45f,.35f};
        if (K == "fortress") S.Carrier = {24,4,8,.30f,12.f,"hornet","corsair","anvil",.50f,.35f};
        if (K == "lotus") S.Carrier = {24,4,8,.25f,10.f,"thorn","thistle","foxglove",.55f,.30f};
        if (K == "geode") S.Carrier = {15,3,6,.50f,11.f,"flint","beryl","jasper",.40f,.35f};
        if (K == "solstice") S.Carrier = {20,4,8,.35f,10.5f,"glint","shard","halo",.50f,.30f};
        if (K == "helios") S.Carrier = {24,4,8,.30f,12.f,"shard","halo","scepter",.50f,.35f};
		return S;
	}
}

namespace
{
	TArray<FShipSpec> ActiveCatalogSpecs;
	bool bCatalogReady = false;

	const TArray<FShipSpec>& BaseCatalogSpecs()
	{
		// Fire intervals calibrated to RS2 per-mount cadences (25 Hz ticks -> seconds)
		// and unarmed utility/transport craft (Nymph, Petrel, Atlas, Lumen, Wasp) carry no guns.
		static const TArray<FShipSpec> Specs = {
		// Katuri Empire (13 vessels including Citadel & Starbase 69)
		MakeSpec(TEXT("vesper"),    TEXT("Katuri Vesper"),      TEXT("Katuri_Vesper"),    TEXT("SM_Katuri_Vesper"),    EShipFaction::Katuri, 260.f, 200.f, 9000.f, 175.f, 0.14f, 26.f, 36000.f, 1.4f,  70.f),
		MakeSpec(TEXT("mite"),      TEXT("Katuri Mite"),        TEXT("Katuri_Mite"),      TEXT("SM_Katuri_Mite"),      EShipFaction::Katuri,  40.f,  50.f, 4380.f, 193.f, 2.40f, 12.f, 21600.f, 0.95f, 30.f),
		MakeSpec(TEXT("nymph"),     TEXT("Katuri Nymph"),       TEXT("Katuri_Nymph"),     TEXT("SM_Katuri_Nymph"),     EShipFaction::Katuri,  55.f,  65.f, 3030.f, 146.f, 2.00f,  0.f, 19200.f, 1.0f,  30.f),
		MakeSpec(TEXT("wasp"),      TEXT("Katuri Wasp"),        TEXT("Katuri_Wasp"),      TEXT("SM_Katuri_Wasp"),      EShipFaction::Katuri,  45.f,  60.f, 6750.f, 234.f, 2.00f,  0.f,  6000.f, 2.8f, 200.f, true),
		MakeSpec(TEXT("scarab"),    TEXT("Katuri Scarab"),      TEXT("Katuri_Scarab"),    TEXT("SM_Katuri_Scarab"),    EShipFaction::Katuri, 130.f, 130.f, 3720.f, 166.f, 1.85f, 16.f, 24000.f, 1.25f, 30.f),
		MakeSpec(TEXT("talon"),     TEXT("Katuri Talon"),       TEXT("Katuri_Talon"),     TEXT("SM_Katuri_Talon"),     EShipFaction::Katuri, 105.f, 115.f, 3600.f, 158.f, 1.35f, 18.f, 25200.f, 1.4f,  50.f),
		MakeSpec(TEXT("sickle"),    TEXT("Katuri Sickle"),      TEXT("Katuri_Sickle"),    TEXT("SM_Katuri_Sickle"),    EShipFaction::Katuri, 190.f, 210.f, 3270.f, 142.f, 1.55f, 22.f, 26400.f, 1.65f, 50.f),
		MakeSpec(TEXT("manta"),     TEXT("Katuri Manta"),       TEXT("Katuri_Manta"),     TEXT("SM_Katuri_Manta"),     EShipFaction::Katuri, 380.f, 440.f, 2280.f, 82.f, 0.68f, 26.f, 31200.f, 3.6f,  70.f),
		MakeSpec(TEXT("nautilus"),  TEXT("Katuri Nautilus"),    TEXT("Katuri_Nautilus"),  TEXT("SM_Katuri_Nautilus"),  EShipFaction::Katuri, 440.f, 500.f, 2160.f, 77.f, 0.80f, 26.f, 33600.f, 3.8f,  70.f, false, 0.85f),
		MakeSpec(TEXT("calyx"),     TEXT("Katuri Calyx"),       TEXT("Katuri_Calyx"),     TEXT("SM_Katuri_Calyx"),     EShipFaction::Katuri, 520.f, 600.f, 1860.f, 54.f, 1.40f, 16.f, 28800.f, 4.4f,  70.f),
		MakeSpec(TEXT("citadel"),   TEXT("Katuri Citadel"),     TEXT("Katuri_Citadel"),   TEXT("SM_Katuri_Citadel"),   EShipFaction::Katuri, 550.f, 750.f,    0.f,   0.f, 0.72f, 20.f, 36000.f, 5.2f, 100.f),
		MakeSpec(TEXT("chrysalis"), TEXT("Katuri Chrysalis"),   TEXT("Katuri_Chrysalis"), TEXT("SM_Katuri_Chrysalis"), EShipFaction::Katuri, 680.f, 820.f, 1620.f, 41.f, 1.45f, 18.f, 30000.f, 5.4f,  70.f),
		MakeSpec(TEXT("starbase"),  TEXT("Katuri Starbase 69"), TEXT("Katuri_Starbase"),  TEXT("SM_Katuri_Starbase"),  EShipFaction::Katuri, 1400.f, 2200.f,    0.f,   0.f, 0.75f, 22.f, 43200.f, 7.5f, 100.f),

		// Terran United Fleet (15 vessels including Outpost & Earth Starbase)
		MakeSpec(TEXT("hornet"),    TEXT("Terran Hornet"),      TEXT("Terran_Hornet"),    TEXT("SM_Terran_Hornet"),    EShipFaction::Terran,  55.f,  75.f, 3720.f, 166.f, 2.10f, 14.f, 24000.f, 1.05f, 25.f),
		MakeSpec(TEXT("petrel"),    TEXT("Terran Petrel"),      TEXT("Terran_Petrel"),    TEXT("SM_Terran_Petrel"),    EShipFaction::Terran,  35.f,  45.f, 2670.f, 124.f, 2.00f,  0.f, 19200.f, 0.9f,  30.f),
		MakeSpec(TEXT("kestrel"),   TEXT("Terran Kestrel"),     TEXT("Terran_Kestrel"),   TEXT("SM_Terran_Kestrel"),   EShipFaction::Terran,  45.f,  60.f, 4170.f, 186.f, 2.10f, 12.f, 24000.f, 1.05f, 20.f),
		MakeSpec(TEXT("dart"),      TEXT("Terran Dart"),        TEXT("Terran_Dart"),      TEXT("SM_Terran_Dart"),      EShipFaction::Terran,  35.f,  45.f, 4620.f, 198.f, 1.314f, 11.f, 22800.f, 0.95f, 20.f),
		MakeSpec(TEXT("corsair"),   TEXT("Terran Corsair"),     TEXT("Terran_Corsair"),   TEXT("SM_Terran_Corsair"),   EShipFaction::Terran,  75.f,  95.f, 3420.f, 154.f, 1.95f, 16.f, 26400.f, 1.3f,  40.f),
		MakeSpec(TEXT("anvil"),     TEXT("Terran Anvil"),       TEXT("Terran_Anvil"),     TEXT("SM_Terran_Anvil"),     EShipFaction::Terran, 105.f, 135.f, 2880.f, 118.f, 1.45f, 17.f, 27600.f, 1.5f,  40.f),
		MakeSpec(TEXT("bulwark"),   TEXT("Terran Bulwark"),     TEXT("Terran_Bulwark"),   TEXT("SM_Terran_Bulwark"),   EShipFaction::Terran, 130.f, 155.f, 2970.f, 126.f, 1.25f, 18.f, 26400.f, 1.6f,  50.f),
		MakeSpec(TEXT("twinboom"),  TEXT("Terran Twinboom"),    TEXT("Terran_Twinboom"),  TEXT("SM_Terran_Twinboom"),  EShipFaction::Terran, 105.f, 130.f, 3870.f, 131.f, FlightCombat::TwinLaserCycle, 15.f, FlightCombat::TwinLaserRange, 1.5f,  45.f),
		MakeSpec(TEXT("atlas"),     TEXT("Terran Atlas"),       TEXT("Terran_Atlas"),     TEXT("SM_Terran_Atlas"),     EShipFaction::Terran,  85.f, 120.f, 1980.f, 76.f, 2.00f,  0.f, 21600.f, 1.65f, 50.f),
		MakeSpec(TEXT("halberd"),   TEXT("Terran Halberd"),     TEXT("Terran_Halberd"),   TEXT("SM_Terran_Halberd"),   EShipFaction::Terran, 240.f, 290.f, 2340.f, 82.f, 0.95f, 20.f, 31200.f, 2.9f,  60.f, false, 0.70f),
		MakeSpec(TEXT("lancer"),    TEXT("Terran Lancer"),      TEXT("Terran_Lancer"),    TEXT("SM_Terran_Lancer"),    EShipFaction::Terran, 310.f, 380.f, 2100.f, 72.f, 0.704f, 24.f, 33600.f, 3.5f,  70.f),
		MakeSpec(TEXT("bastion"),   TEXT("Terran Bastion"),     TEXT("Terran_Bastion"),   TEXT("SM_Terran_Bastion"),   EShipFaction::Terran, 480.f, 580.f, 1740.f, 49.f, 0.288f, 26.f, 36000.f, 4.9f,  80.f, false, 0.85f),
		MakeSpec(TEXT("haven"),     TEXT("Terran Haven"),       TEXT("Terran_Haven"),     TEXT("SM_Terran_Haven"),     EShipFaction::Terran, 560.f, 700.f, 1560.f, 41.f, 1.40f, 18.f, 31200.f, 5.2f,  70.f),
		MakeSpec(TEXT("outpost"),   TEXT("Terran Outpost"),     TEXT("Terran_Outpost"),   TEXT("SM_Terran_Outpost"),   EShipFaction::Terran, 900.f,1400.f,    0.f,   0.f, 0.65f, 22.f, 40800.f, 6.5f, 100.f),
		MakeSpec(TEXT("fortress"),  TEXT("Terran Earth Starbase"), TEXT("Terran_Fortress"), TEXT("SM_Terran_Fortress"), EShipFaction::Terran, 1800.f, 3000.f, 0.f, 0.f, 0.58f, 26.f, 45600.f, 8.5f, 100.f),

		// Syrrith Conclave: quick, strong shields, thin hulls.
		MakeSpec(TEXT("thorn"), TEXT("Syrrith Thorn"), TEXT("Syrrith_Thorn"), TEXT("SM_Syrrith_Thorn"), EShipFaction::Syrrith, 50.f, 34.f, 4740.f, 205.f, 1.9f, 11.f, 22800.f, 0.95f, 20.f),
		MakeSpec(TEXT("thistle"), TEXT("Syrrith Thistle"), TEXT("Syrrith_Thistle"), TEXT("SM_Syrrith_Thistle"), EShipFaction::Syrrith, 85.f, 62.f, 3900.f, 172.f, 1.9f, 15.f, 25200.f, 1.1f, 30.f),
		MakeSpec(TEXT("foxglove"), TEXT("Syrrith Foxglove"), TEXT("Syrrith_Foxglove"), TEXT("SM_Syrrith_Foxglove"), EShipFaction::Syrrith, 120.f, 92.f, 3120.f, 128.f, 1.35f, 18.f, 27600.f, 1.5f, 45.f),
		MakeSpec(TEXT("briar"), TEXT("Syrrith Briar"), TEXT("Syrrith_Briar"), TEXT("SM_Syrrith_Briar"), EShipFaction::Syrrith, 135.f, 95.f, 3900.f, 135.f, FlightCombat::TwinLaserCycle, 15.f, FlightCombat::TwinLaserRange, 1.5f, 45.f),
		MakeSpec(TEXT("samara"), TEXT("Syrrith Samara"), TEXT("Syrrith_Samara"), TEXT("SM_Syrrith_Samara"), EShipFaction::Syrrith, 110.f, 90.f, 2160.f, 82.f, 2.f, 0.f, 21600.f, 1.6f, 50.f),
		MakeSpec(TEXT("willow"), TEXT("Syrrith Willow"), TEXT("Syrrith_Willow"), TEXT("SM_Syrrith_Willow"), EShipFaction::Syrrith, 300.f, 230.f, 2520.f, 88.f, 0.95f, 19.f, 31200.f, 2.9f, 60.f),
		MakeSpec(TEXT("yew"), TEXT("Syrrith Yew"), TEXT("Syrrith_Yew"), TEXT("SM_Syrrith_Yew"), EShipFaction::Syrrith, 390.f, 300.f, 2220.f, 76.f, 0.7f, 23.f, 33600.f, 3.6f, 70.f),
		MakeSpec(TEXT("hemlock"), TEXT("Syrrith Hemlock"), TEXT("Syrrith_Hemlock"), TEXT("SM_Syrrith_Hemlock"), EShipFaction::Syrrith, 600.f, 450.f, 1860.f, 52.f, 0.3f, 24.f, 36000.f, 4.9f, 80.f),
		MakeSpec(TEXT("lotus"), TEXT("Syrrith Lotus"), TEXT("Syrrith_Lotus"), TEXT("SM_Syrrith_Lotus"), EShipFaction::Syrrith, 690.f, 560.f, 1620.f, 43.f, 1.4f, 17.f, 31200.f, 5.2f, 70.f),
		MakeSpec(TEXT("banyan"), TEXT("Syrrith Banyan"), TEXT("Syrrith_Banyan"), TEXT("SM_Syrrith_Banyan"), EShipFaction::Syrrith, 1500.f, 1750.f, 0.f, 0.f, 0.6f, 23.f, 43200.f, 7.5f, 100.f),

		// Ozuun Synod: slow, weak shields, hulls of solid stone, heavy rounds.
		MakeSpec(TEXT("flint"), TEXT("Ozuun Flint"), TEXT("Ozuun_Flint"), TEXT("SM_Ozuun_Flint"), EShipFaction::Ozuun, 26.f, 56.f, 4260.f, 180.f, 2.1f, 13.f, 22800.f, 0.95f, 25.f),
		MakeSpec(TEXT("beryl"), TEXT("Ozuun Beryl"), TEXT("Ozuun_Beryl"), TEXT("SM_Ozuun_Beryl"), EShipFaction::Ozuun, 45.f, 100.f, 3480.f, 150.f, 2.1f, 17.f, 25200.f, 1.1f, 35.f),
		MakeSpec(TEXT("jasper"), TEXT("Ozuun Jasper"), TEXT("Ozuun_Jasper"), TEXT("SM_Ozuun_Jasper"), EShipFaction::Ozuun, 85.f, 160.f, 2700.f, 108.f, 1.55f, 21.f, 27600.f, 1.6f, 55.f),
		MakeSpec(TEXT("garnet"), TEXT("Ozuun Garnet"), TEXT("Ozuun_Garnet"), TEXT("SM_Ozuun_Garnet"), EShipFaction::Ozuun, 90.f, 165.f, 3540.f, 118.f, FlightCombat::TwinLaserCycle, 17.f, FlightCombat::TwinLaserRange, 1.6f, 55.f),
		MakeSpec(TEXT("galena"), TEXT("Ozuun Galena"), TEXT("Ozuun_Galena"), TEXT("SM_Ozuun_Galena"), EShipFaction::Ozuun, 60.f, 160.f, 1860.f, 70.f, 2.f, 0.f, 21600.f, 1.7f, 60.f),
		MakeSpec(TEXT("obsidian"), TEXT("Ozuun Obsidian"), TEXT("Ozuun_Obsidian"), TEXT("SM_Ozuun_Obsidian"), EShipFaction::Ozuun, 190.f, 360.f, 2160.f, 74.f, 1.05f, 23.f, 31200.f, 3.0f, 70.f),
		MakeSpec(TEXT("basalt"), TEXT("Ozuun Basalt"), TEXT("Ozuun_Basalt"), TEXT("SM_Ozuun_Basalt"), EShipFaction::Ozuun, 250.f, 470.f, 1920.f, 64.f, 0.8f, 28.f, 33600.f, 3.7f, 80.f),
		MakeSpec(TEXT("onyx"), TEXT("Ozuun Onyx"), TEXT("Ozuun_Onyx"), TEXT("SM_Ozuun_Onyx"), EShipFaction::Ozuun, 380.f, 720.f, 1560.f, 44.f, 0.34f, 30.f, 36000.f, 5.1f, 90.f),
		MakeSpec(TEXT("geode"), TEXT("Ozuun Geode"), TEXT("Ozuun_Geode"), TEXT("SM_Ozuun_Geode"), EShipFaction::Ozuun, 460.f, 860.f, 1440.f, 38.f, 1.5f, 20.f, 31200.f, 5.4f, 80.f),
		MakeSpec(TEXT("monolith"), TEXT("Ozuun Monolith"), TEXT("Ozuun_Monolith"), TEXT("SM_Ozuun_Monolith"), EShipFaction::Ozuun, 1100.f, 2300.f, 0.f, 0.f, 0.66f, 27.f, 43200.f, 8.0f, 100.f),

		// Aurean Dominion (11 vessels): strong shields over light hulls
		MakeSpec(TEXT("glint"), TEXT("Aurean Glint"), TEXT("Aurean_Glint"), TEXT("SM_Aurean_Glint"), EShipFaction::Aurean, 50.f, 35.f, 5000.f, 205.f, 1.6f, 11.f, 22800.f, 0.95f, 20.f),
		MakeSpec(TEXT("shard"), TEXT("Aurean Shard"), TEXT("Aurean_Shard"), TEXT("SM_Aurean_Shard"), EShipFaction::Aurean, 70.f, 60.f, 4300.f, 184.f, 1.9f, 14.f, 24000.f, 1.05f, 25.f),
		MakeSpec(TEXT("lumen"), TEXT("Aurean Lumen"), TEXT("Aurean_Lumen"), TEXT("SM_Aurean_Lumen"), EShipFaction::Aurean, 60.f, 50.f, 3200.f, 140.f, 2.f, 0.f, 19200.f, 0.95f, 30.f),
		MakeSpec(TEXT("halo"), TEXT("Aurean Halo"), TEXT("Aurean_Halo"), TEXT("SM_Aurean_Halo"), EShipFaction::Aurean, 120.f, 90.f, 3900.f, 168.f, 1.7f, 17.f, 25200.f, 1.3f, 40.f),
		MakeSpec(TEXT("scepter"), TEXT("Aurean Scepter"), TEXT("Aurean_Scepter"), TEXT("SM_Aurean_Scepter"), EShipFaction::Aurean, 120.f, 130.f, 2900.f, 112.f, 2.2f, 26.f, 30000.f, 1.5f, 40.f),
		MakeSpec(TEXT("eclipse"), TEXT("Aurean Eclipse"), TEXT("Aurean_Eclipse"), TEXT("SM_Aurean_Eclipse"), EShipFaction::Aurean, 150.f, 140.f, 3300.f, 140.f, 1.4f, 18.f, 26400.f, 1.6f, 50.f),
		MakeSpec(TEXT("obelisk"), TEXT("Aurean Obelisk"), TEXT("Aurean_Obelisk"), TEXT("SM_Aurean_Obelisk"), EShipFaction::Aurean, 290.f, 270.f, 2400.f, 84.f, 0.9f, 21.f, 31200.f, 3.f, 60.f),
		MakeSpec(TEXT("corona"), TEXT("Aurean Corona"), TEXT("Aurean_Corona"), TEXT("SM_Aurean_Corona"), EShipFaction::Aurean, 430.f, 420.f, 2150.f, 74.f, 0.7f, 24.f, 33600.f, 3.6f, 70.f),
		MakeSpec(TEXT("zenith"), TEXT("Aurean Zenith"), TEXT("Aurean_Zenith"), TEXT("SM_Aurean_Zenith"), EShipFaction::Aurean, 560.f, 620.f, 1700.f, 47.f, 0.3f, 26.f, 36000.f, 5.f, 80.f),
		MakeSpec(TEXT("solstice"), TEXT("Aurean Solstice"), TEXT("Aurean_Solstice"), TEXT("SM_Aurean_Solstice"), EShipFaction::Aurean, 640.f, 700.f, 1560.f, 41.f, 1.4f, 18.f, 31200.f, 5.3f, 70.f),
		MakeSpec(TEXT("helios"), TEXT("Aurean Helios"), TEXT("Aurean_Helios"), TEXT("SM_Aurean_Helios"), EShipFaction::Aurean, 1700.f, 2700.f, 0.f, 0.f, 0.6f, 25.f, 45600.f, 8.f, 100.f),
		};
		return Specs;
	}
}

void FShipCatalog::RefreshFromConfig()
{
	ActiveCatalogSpecs = BaseCatalogSpecs();
	for (FShipSpec& Spec : ActiveCatalogSpecs)
	{
		if (Spec.Role == EAITacticalRole::LaserKiter)
		{
			Spec.FireInterval = FlightCombat::GetTwinLaserCycle();
			Spec.WeaponRange = FlightCombat::GetTwinLaserRange();
		}
	}
	FSpaceGameConfig::ApplyShipOverrides(ActiveCatalogSpecs);
	bCatalogReady = true;
}

const TArray<FShipSpec>& FShipCatalog::GetAll()
{
	if (!bCatalogReady)
	{
		// Triggers lazy load of SpaceFighterConfig.ini and calls RefreshFromConfig().
		(void)FSpaceGameConfig::Get();
		if (!bCatalogReady) RefreshFromConfig();
	}
	return ActiveCatalogSpecs;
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

FString FShipCatalog::ClassName(FString DisplayName)
{
	for (const EShipFaction Side : Factions::All)
		if (DisplayName.RemoveFromStart(FString(Factions::Name(Side)) + TEXT(" "))) break;
	return DisplayName;
}

// Aurean drives burn violet like those of the Ozuun. Their gold shots tell them apart.
FLinearColor FShipCatalog::FactionAccent(EShipFaction Faction)
{
	static const FLinearColor Hues[Factions::Count] = {{.24f, .96f, .88f}, {1.f, .58f, .24f}, {.22f, 1.f, .16f}, {.62f, .20f, 1.f}, {.58f, .32f, 1.f}};
	return Hues[int32(Faction)];
}

FLinearColor FShipCatalog::FactionBolt(EShipFaction Faction)
{
	static const FLinearColor Hues[Factions::Count] = {{.28f, .98f, .88f}, {1.f, .52f, .20f}, {.26f, 1.f, .12f}, {.66f, .22f, 1.f}, {1.f, .80f, .30f}};
	return Hues[int32(Faction)];
}

// The portable recipes name simple finishes M_<Finish>. Override just these
// on the component so published, individually painted hulls keep their maps.
// Clear previous assignments when the player cycles hulls on the flight range.
void FShipCatalog::ApplyFinishes(UStaticMeshComponent* Hull)
{
    if (!Hull || !Hull->GetStaticMesh()) return;
    Hull->EmptyOverrideMaterials();
    if (!FApp::CanEverRender()) return;
    // Centre X and radius of Station/Core in local cm, then the number
    // of deck sectors. Reset these when switching back to a normal ship.
    const FName MeshName = Hull->GetStaticMesh()->GetFName();
    FVector4f Station(0,0,0,0);
    if (MeshName == TEXT("SM_Terran_Outpost")) Station = FVector4f(-989.5f,6630.f,12.f,0.f);
    if (MeshName == TEXT("SM_Terran_Fortress")) Station = FVector4f(90.3f,9074.f,16.f,0.f);
    Hull->SetCustomPrimitiveDataVector4f(0,Station);
    Hull->SetCustomPrimitiveDataVector4f(4, FVector4f(0,0,0,0));
    for (int32 Scar=8; Scar<32; Scar+=4) Hull->SetCustomPrimitiveDataVector4f(Scar, FVector4f(0,0,0,0));

    static const TSet<FName> FinishNames = {
        TEXT("Ceramic"), TEXT("Alloy"), TEXT("Graphite"), TEXT("Titanium"),
        TEXT("Solar"), TEXT("Visor"), TEXT("Ice"), TEXT("Flame"),
        TEXT("Carapace"), TEXT("Vermilion"), TEXT("Wine"), TEXT("Tendon"),
        TEXT("Indigo"), TEXT("Gold"), TEXT("Ocellus"), TEXT("Pearl"),
        TEXT("Emerald"), TEXT("Jade"), TEXT("Night"), TEXT("Ivory"), TEXT("Rib"), TEXT("Spring"),
        TEXT("Amethyst"), TEXT("Obsidian"), TEXT("Quartz"), TEXT("Inlay"), TEXT("Violet"),
        TEXT("Aurum"), TEXT("Brass"), TEXT("Bone"), TEXT("Sable"), TEXT("Prism"), TEXT("Lilac")
    };
    const auto& Slots = Hull->GetStaticMesh()->GetStaticMaterials();
    for (int32 I=0; I<Slots.Num(); ++I)
    {
        const UMaterialInterface* Original = Slots[I].MaterialInterface;
        if (!Original) continue;
        FString Name = Original->GetName();
        if (!Name.RemoveFromStart(TEXT("M_")) || !FinishNames.Contains(FName(*Name))) continue;
        const FString Path = FString::Printf(TEXT("/Game/Materials/Hull/MI_%s.MI_%s"),*Name,*Name);
        UMaterialInterface* Finish = LoadObject<UMaterialInterface>(nullptr,*Path);
        if (ensureMsgf(Finish,TEXT("Missing fleet finish %s"),*Path)) Hull->SetMaterial(I,Finish);
    }
}
