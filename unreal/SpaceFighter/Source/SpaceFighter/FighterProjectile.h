#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShipCatalog.h"
#include "FighterProjectile.generated.h"

enum class EFlightRound : uint8 { Plasma, Pulse, Seeker, Rocket };

class UPointLightComponent;
class UProjectileMovementComponent;
class USphereComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class SPACEFIGHTER_API AFighterProjectile : public AActor
{
	GENERATED_BODY()

public:
	AFighterProjectile();
	void ConfigureRound(EFlightRound InRound, AActor* Target);
	bool Tracks(const AActor* Actor) const
	{
		return !bConsumed && (Round == EFlightRound::Seeker || Round == EFlightRound::Rocket)
			&& GuidanceTarget.Get() == Actor;
	}
	EFlightRound GetRound() const { return Round; }
	bool IsPlayerOwned() const { return bPlayerOwned; }
	bool IsConsumed() const { return bConsumed; }
	float GetCollisionRadius() const;
	FVector GetVelocity2D() const;
	FVector GetPrevLocation() const { return PrevLocation; }
	virtual void Tick(float Dt) override;

	void InitProjectile(AActor* InOwner,
	                    const FVector& InitialVelocity,
	                    const FLinearColor& BoltColor,
	                    EShipFaction InFaction,
	                    float InDamage,
	                    float BoltScale = 1.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float Damage = 22.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	EShipFaction SourceFaction = EShipFaction::Katuri;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USphereComponent> Collision;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> BoltMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> AuraMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UPointLightComponent> BoltLight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UProjectileMovementComponent> Movement;

	UFUNCTION()
	void HandleHit(UPrimitiveComponent* HitComp, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	               FVector NormalImpulse, const FHitResult& Hit);

private:
	static bool IsGuidanceTargetAlive(const AActor* Target);
	bool CanIntercept(const AFighterProjectile* Other) const;
	void ResolveInterception(AFighterProjectile* Other, const FVector& ImpactLoc);

	EFlightRound Round = EFlightRound::Plasma;
	TWeakObjectPtr<AActor> GuidanceTarget;
	FVector PrevLocation = FVector::ZeroVector;
	float Age = 0.f;
	float NominalSpeed = 22000.f;
	float RocketYawDeg = 0.f;
	float ActiveScale = 1.f;
	bool bPlayerOwned = false;
	bool bConsumed = false;
	bool bPassedPlayer = false;
	bool bWarnedPlayer = false;

	UPROPERTY()
	TObjectPtr<UStaticMesh> SphereMesh;

	UPROPERTY()
	TObjectPtr<UStaticMesh> ConeMesh;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> SeekerRing;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Trail;

	FLinearColor ActiveColor = FLinearColor(0.14f, 0.96f, 1.0f);
};
