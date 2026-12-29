#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShipCatalog.h"
#include "FighterProjectile.generated.h"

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
	TObjectPtr<UPointLightComponent> BoltLight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UProjectileMovementComponent> Movement;

	UFUNCTION()
	void HandleHit(UPrimitiveComponent* HitComp, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	               FVector NormalImpulse, const FHitResult& Hit);

private:
	FLinearColor ActiveColor = FLinearColor(0.28f, 0.98f, 0.86f);
};
