#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShipCatalog.h"
#include "FighterProjectile.generated.h"

enum class EFlightRound : uint8 { Plasma, Pulse, Seeker, Rocket };
// Rendering is separate from the four gameplay and interception categories.
enum class EShotStyle : uint8 { Cannon, Beam, Ion, Salvo, Pulse, Seeker, Rocket, TwinLaser = 8 }; // Shader slot 7 draws muzzle jets.

class UAudioComponent;
class UPointLightComponent;
class UProjectileMovementComponent;
class USphereComponent;
class UStaticMeshComponent;

UCLASS()
class SPACEFIGHTER_API AFighterProjectile : public AActor
{
	GENERATED_BODY()

public:
	AFighterProjectile();
	void InitTwinBeam(UStaticMeshComponent& Hull, FName Socket, FVector Direction, FLinearColor Color, float DamagePerSecond);
	void SetBeamAudio(UAudioComponent* InAudio);
	bool bBeamHitting = false;
    FVector GetBeamEnd() const { return BeamEnd; }
    const AActor* GetBeamVictim() const { return BeamVictim.Get(); }
	void ConfigureRound(EFlightRound InRound, AActor* Target);
	bool Tracks(const AActor* Actor) const
	{
		return !bConsumed && (Round == EFlightRound::Seeker || Round == EFlightRound::Rocket)
			&& GuidanceTarget.Get() == Actor;
	}
	EFlightRound GetRound() const { return Round; }
	EShotStyle GetStyle() const { return Style; }
	bool IsPlayerOwned() const { return bPlayerOwned; }
	bool IsConsumed() const { return bConsumed; }
	float GetCollisionRadius() const;
	FVector GetVelocity2D() const;
	FVector GetPrevLocation() const { return PrevLocation; }
	virtual void Tick(float Dt) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	void InitProjectile(AActor* InOwner,
	                    const FVector& InitialVelocity,
	                    const FLinearColor& BoltColor,
	                    EShipFaction InFaction,
	                    float InDamage,
	                    float BoltScale = 1.0f,
	                    EShotStyle ShotStyle = EShotStyle::Cannon);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float Damage = 22.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	EShipFaction SourceFaction = EShipFaction::Katuri;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USphereComponent> Collision;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UPointLightComponent> BoltLight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UProjectileMovementComponent> Movement;

	UFUNCTION()
	void HandleHit(UPrimitiveComponent* HitComp, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	               FVector NormalImpulse, const FHitResult& Hit);

private:
	void UpdateTwinBeam(float Dt);
	TWeakObjectPtr<UStaticMeshComponent> BeamHull;
	FName BeamSocket;
	FVector LocalBeamDir = FVector::ForwardVector;
	FVector BeamEnd = FVector::ZeroVector;
	float SparkTimer = 0.f;
    bool bPierced = false;
    float BeamTime = 0.f;
	float BeamDamageTime = 0.f;
	TWeakObjectPtr<AActor> BeamVictim;
	TWeakObjectPtr<UAudioComponent> BeamAudio;

	static bool IsGuidanceTargetAlive(const AActor* Target);
	bool CanIntercept(const AFighterProjectile* Other) const;
	void ResolveInterception(AFighterProjectile* Other, const FVector& ImpactLoc);

	EFlightRound Round = EFlightRound::Plasma;
	TWeakObjectPtr<AActor> GuidanceTarget;
	FVector PrevLocation = FVector::ZeroVector;
	EShotStyle Style = EShotStyle::Cannon;
	float NominalSpeed = 22000.f;
	float RocketYawDeg = 0.f;
	bool bPlayerOwned = false;
	bool bConsumed = false;
	bool bPassedPlayer = false;
	bool bWarnedPlayer = false;

	FLinearColor ActiveColor = FLinearColor(0.14f, 0.96f, 1.0f);
};
