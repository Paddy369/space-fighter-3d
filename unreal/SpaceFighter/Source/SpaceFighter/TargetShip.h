#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShipCatalog.h"
#include "TargetShip.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class SPACEFIGHTER_API ATargetShip : public AActor
{
	GENERATED_BODY()

public:
	ATargetShip();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HullMesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Target")
	float MaxHealth = 100.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Target")
	float CurrentHealth = 100.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Target")
	bool bDestroyed = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Target")
	FString DisplayName = TEXT("Katuri Vesper");

	UFUNCTION(BlueprintCallable, Category = "Target")
	void ResetTarget();

	void SetTargetFaction(EShipFaction OpposingFaction);

	virtual float TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
	                         AController* EventInstigator, AActor* DamageCauser) override;

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	void AttachEnginePlumes();
	void SpawnDestructionBurst() const;

	FTransform InitialTransform;
	EShipFaction TargetFaction = EShipFaction::Katuri;
	float HitFlashTimer = 0.f;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> HitFlashLight;
};
