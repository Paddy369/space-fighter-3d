#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpacePowerup.generated.h"

class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EPowerupType : uint8
{
	ShieldBoost UMETA(DisplayName = "Shield Boost"),
	BeamWeapon  UMETA(DisplayName = "Beam Weapon"),
	BoltWeapon  UMETA(DisplayName = "Bolt Weapon"),
	Rockets     UMETA(DisplayName = "Rockets"),
	DoubleFire  UMETA(DisplayName = "Double Fire")
};

UCLASS()
class SPACEFIGHTER_API ASpacePowerup : public AActor
{
	GENERATED_BODY()

public:
	ASpacePowerup();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Powerup")
	EPowerupType PowerupType = EPowerupType::ShieldBoost;

	void InitPowerup(EPowerupType InType, const FVector& VictimVelocity);
	static FLinearColor ColorForType(EPowerupType Type);
	static FString LabelForType(EPowerupType Type);
	static ASpacePowerup* SpawnPowerup(UWorld* World, const FVector& Location,
	                                   EPowerupType InType, const FVector& VictimVelocity);

protected:
	virtual void Tick(float DeltaTime) override;

private:
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> CoreMesh;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> RingMesh;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> OuterRingMesh;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> GlowLight;

	UPROPERTY()
	TObjectPtr<UStaticMesh> SphereMesh;

	UPROPERTY()
	TObjectPtr<UStaticMesh> CylinderMesh;

	FVector DriftVelocity = FVector::ZeroVector;
	float Age = 0.f;
	float MaxLifetime = 20.f;
};
