#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceEffectActor.generated.h"

class AAIShip;
class UPointLightComponent;
class UStaticMeshComponent;

UENUM()
enum class ESpaceEffectType : uint8
{
	WarpFlash,
	HitSpark,
	ShieldRipple,
	ShipExplosion,
	MuzzleFlash,
	DebrisSpark
};

UCLASS()
class SPACEFIGHTER_API ASpaceEffectActor : public AActor
{
	GENERATED_BODY()

public:
	ASpaceEffectActor();

	void InitEffect(ESpaceEffectType InType, const FLinearColor& Color, float InScale, float InDuration);

	static void WarpIn(AAIShip* Ship, float Delay);
	static void SpawnWarpFlash(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale = 1.f);
	static void SpawnMuzzleFlash(UWorld* World, const FVector& Location, const FVector& Direction,
	                             const FLinearColor& Color, float Scale = 1.f);
	static void SpawnHitSpark(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale = 1.f);
	static void SpawnShieldRipple(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale = 1.f);
	static void SpawnExplosion(UWorld* World, const FVector& Location, float Scale = 1.f);

protected:
	virtual void Tick(float DeltaTime) override;

private:
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> CoreMesh;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> RingMesh;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> FlashLight;

	ESpaceEffectType EffectType = ESpaceEffectType::HitSpark;
	TWeakObjectPtr<AAIShip> Arrival;
	FVector NormalScale = FVector::OneVector;
	FVector DebrisVelocity = FVector::ZeroVector;
	float Elapsed = 0.f;
	float Duration = 0.2f;
	float BaseScale = 1.f;
	float PeakIntensity = 40000.f;
};
