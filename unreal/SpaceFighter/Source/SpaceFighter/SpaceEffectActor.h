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
	ShieldRipple,
	ShipExplosion,
    PickupRing
};

UCLASS()
class SPACEFIGHTER_API ASpaceEffectActor : public AActor
{
	GENERATED_BODY()

public:
	ASpaceEffectActor();

	void InitEffect(ESpaceEffectType InType, const FLinearColor& Color, float InScale, float InDuration);
	void RefreshShieldRipple(const FLinearColor& Color, float InScale, const FVector& ContactAxis);

	static void WarpIn(AAIShip* Ship, float Delay);
	static void SpawnWarpFlash(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale = 1.f);
	static void SpawnMuzzleFlash(UWorld* World, const FVector& Location, const FVector& Direction,
	                             const FLinearColor& Color, float Scale = 1.f);
	static void SpawnHitSpark(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale = 1.f);
	static void SpawnShieldRipple(UWorld* World, const FVector& Location, const FLinearColor& Color,
	                              float Scale = 1.f, AActor* ShieldOwner = nullptr, AActor* DamageCauser = nullptr);
	static void SpawnPickupRing(UWorld* World, FVector Location, FLinearColor Color);
	// A minor blast on a burning hull: no shake, and a muffled cue.
	static void SpawnSecondary(UWorld* World, const FVector& Location, float Scale);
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

	ESpaceEffectType EffectType = ESpaceEffectType::WarpFlash;
	TWeakObjectPtr<AAIShip> Arrival;
	TWeakObjectPtr<AActor> ProtectedShip;
	float BlastRoll = 0.f;
	int8 GateSide = 0;
	void UpdateVisuals(float T);
	void FitShield();
	static ASpaceEffectActor* SpawnBlast(UWorld* World, const FVector& Location, float Scale);
	bool bRing = false;
	int32 Echoes = 0;
	float NextEcho = 0.f;
	FVector NormalScale = FVector::OneVector;
	float Elapsed = 0.f;
	float Duration = 0.2f;
	float BaseScale = 1.f;
	float PeakIntensity = 40000.f;
};
