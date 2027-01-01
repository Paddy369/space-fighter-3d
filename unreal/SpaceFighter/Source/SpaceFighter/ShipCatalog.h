#pragma once

#include "CoreMinimal.h"
#include "ShipCatalog.generated.h"

UENUM(BlueprintType)
enum class EShipFaction : uint8
{
	Katuri UMETA(DisplayName = "Katuri Empire"),
	Terran UMETA(DisplayName = "United Fleet")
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
};

class UStaticMeshComponent;

class SPACEFIGHTER_API FShipCatalog
{
public:
	static const TArray<FShipSpec>& GetAll();
	static void RefreshFromConfig();
	static const FShipSpec* Find(FName Key);
	static int32 IndexOf(FName Key);
	static FLinearColor FactionAccent(EShipFaction Faction);
	static FLinearColor FactionBolt(EShipFaction Faction);
	static void ApplyFinishes(UStaticMeshComponent* Hull);
};
