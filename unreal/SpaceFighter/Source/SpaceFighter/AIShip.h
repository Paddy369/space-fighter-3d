#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShipCatalog.h"
#include "AIShip.generated.h"

class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EAIBehavior : uint8
{
	Patrol,
	HoldBase,
	EscortToJump,
	TransportRun,
	StationaryOutpost,
	Combat,
	Rammer,
	Retreat,
	RegroupAtOutpost
};

UCLASS()
class SPACEFIGHTER_API AAIShip : public AActor
{
	GENERATED_BODY()

public:
	AAIShip();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HullMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ship")
	FName ShipKey = NAME_None;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ship")
	FString DisplayName;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ship")
	EShipFaction Faction = EShipFaction::Terran;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	EAIBehavior Behavior = EAIBehavior::Combat;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	FVector HomeLocation = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	FVector JumpPointLocation = FVector(46000.f, 22000.f, 0.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	float PatrolRadius = 5500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	float DefenseRadius = 21000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsAlliedObjective = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsTransport = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsCarrier = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsCarrierCraft = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsBossOutpost = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bCutsceneShip = false;

	bool bArriving = false;
	bool bClearToJump = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bEscaped = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float IncomingDamageMultiplier = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float MaxShield = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float MaxHull = 80.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float CurrentShield = 80.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float CurrentHull = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	TArray<FVector> PatrolWaypoints;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	bool bLastHitByPlayer = false;

	float LastPlayerHitTime = -100.f;
	float PlayerDamageDealt = 0.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	bool bDestroyed = false;

	UFUNCTION(BlueprintCallable, Category = "Ship")
	void ConfigureShip(FName InShipKey, EShipFaction InFaction, const FString& Callsign = TEXT(""));

	void TriggerWarpOut();
	void ForceExplode(bool bSplashEnemies = false);
	FVector GetVelocityVector() const { return Velocity; }
	FVector GetHullHalfExtents() const { return HullHalfExtents; }
	float GetShipLengthCm() const { return ShipLengthCm; }
	float GetExplosionScale() const { return Spec.ExplosionScale; }
	float GetContactDamage() const { return Spec.ContactDamage; }
	bool IsStationary() const { return Behavior == EAIBehavior::StationaryOutpost; }
	bool WasCreditedToPlayer(float WorldTime) const;

	virtual float TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
	                         AController* EventInstigator, AActor* DamageCauser) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaTime) override;

private:
	void AttachExhaust();
	AActor* AcquireTarget();
	float NextFireDelay(float Low, float High) const;
	void FireAt(AActor* Target);

	FShipSpec Spec;
	TArray<FName> WeaponSockets;
	TArray<FName> BaySockets;
	TArray<TWeakObjectPtr<AAIShip>> LaunchedWing;
	TWeakObjectPtr<AActor> CachedTarget;
	float RetargetTimer = 0.f;

	FVector Velocity = FVector::ZeroVector;
	FVector HullHalfExtents = FVector(700.f, 500.f, 180.f);
	float FormationPhase = 0.f;
	float FormationTime = 0.f;
	float ShipLengthCm = 1400.f;
	float VisualBankDeg = 0.f;
	float FireCooldown = 0.4f;
	float RetreatTimer = 0.f;
	float PatrolAngle = 0.f;
	float OrbitDir = 1.f;
	float TimeSinceHit = 10.f;
	float CarrierLaunchTimer = 7.f;
	int32 CarrierLaunchRemaining = 6;
	int32 NextWeaponIndex = 0;
	int32 NextBayIndex = 0;
	int32 CurrentWaypointIndex = 0;
	float DamageSmokeTimer = 0.5f;
	float ContactDamageCooldown = 0.f;
	bool bWarpingOut = false;
};
