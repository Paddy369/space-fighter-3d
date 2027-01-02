#pragma once

#include "CoreMinimal.h"
#include "ShipCatalog.generated.h"

UENUM(BlueprintType)
enum class EShipFaction : uint8
{
	Katuri UMETA(DisplayName = "Katuri Empire"),
	Terran UMETA(DisplayName = "United Fleet"),
	// A livery only. Aurean ships fight on the Terran side of every battle: see FShipCatalog::SideOf.
	Aurean UMETA(DisplayName = "Aurean Dominion")
};

enum class EAITacticalRole : uint8
{
    Interceptor, StrikeFighter, Bomber, LaserKiter, EscortScreen,
    CapitalLine, Carrier, Rammer, Transport, Station
};

struct FCarrierSpec
{
    int32 Reserve = 0;
    int32 Burst = 0;
    int32 ActiveCap = 0;
    float Stagger = 0.f;
    float Cooldown = 0.f;
    FName Light, Medium, Heavy;
    float LightChance = 0.f;
    float MediumChance = 0.f;
};

USTRUCT(BlueprintType)
struct SPACEFIGHTER_API FShipSpec
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	FName Key = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	FString DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	FString MeshPath;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	EShipFaction Faction = EShipFaction::Katuri;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float MaxShield = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float MaxHull = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float MaxSpeed = 3800.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float TurnRateDeg = 68.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float FireInterval = 0.75f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float WeaponDamage = 12.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float WeaponRange = 22000.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float ExplosionScale = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float ContactDamage = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	bool bIsRammer = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly)
	float ModelScale = 1.0f;
    EAITacticalRole Role = EAITacticalRole::Interceptor;
    FCarrierSpec Carrier;
};

class UStaticMeshComponent;

class SPACEFIGHTER_API FShipCatalog
{
public:
	static const TArray<FShipSpec>& GetAll();
	static void RefreshFromConfig();
	static const FShipSpec* Find(FName Key);
	static int32 IndexOf(FName Key);
	// The side a hull fights on. Battles have two: the pilot's Katuri and everyone hostile to them.
	static EShipFaction SideOf(EShipFaction Livery) { return Livery == EShipFaction::Katuri ? EShipFaction::Katuri : EShipFaction::Terran; }
	// Ship class without its faction, for tight labels.
	static FString ClassName(FString DisplayName);
	static FLinearColor FactionAccent(EShipFaction Faction);
	static FLinearColor FactionBolt(EShipFaction Faction);
	static void ApplyFinishes(UStaticMeshComponent* Hull);
};
