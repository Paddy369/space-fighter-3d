#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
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

	void InitProjectile(AActor* InOwner, const FVector& InitialVelocity, const FLinearColor& BoltColor);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float Damage = 25.f;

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
	void SpawnImpactFlash(const FVector& Location, const FLinearColor& Color) const;

	FLinearColor ActiveColor = FLinearColor(0.35f, 0.92f, 1.0f);
};
