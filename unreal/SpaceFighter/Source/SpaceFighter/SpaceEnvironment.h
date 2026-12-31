#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceEnvironment.generated.h"

class UAudioComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS()
class SPACEFIGHTER_API ASpaceEnvironment : public AActor
{
	GENERATED_BODY()

public:
	ASpaceEnvironment();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Environment")
	FVector PlanetLocation = FVector(-18000.f, -10000.f, -24000.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Environment")
	float PlanetRadiusCm = 17000.f;

	UFUNCTION(BlueprintCallable, Category = "Environment")
	void SetSectorVisuals(int32 MissionNumber);

	UFUNCTION(BlueprintCallable, Category = "Environment")
	void SetJumpPoint(bool bVisible, const FVector& Location, FLinearColor Color = FLinearColor(1.0f, 0.82f, 0.28f));

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> SkyDome;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> PlanetMesh;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> CloudMesh;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> AtmosphereMesh;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> MoonMesh;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> SaturnRingsMesh;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> JumpPointDisc;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UStaticMeshComponent> SunCoronaMesh;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TArray<TObjectPtr<UStaticMeshComponent>> NebulaPlanes;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> SkyMID;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> PlanetMID;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> CloudMID;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> AtmosphereMID;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> JumpPointMID;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> SunCoronaMID;

	UPROPERTY()
	TArray<TObjectPtr<UMaterialInstanceDynamic>> NebulaMIDs;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UPointLightComponent> PlanetRimLight;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UInstancedStaticMeshComponent> StarsWhite;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UInstancedStaticMeshComponent> StarsBlue;

	UPROPERTY(VisibleAnywhere, Category = "Environment")
	TObjectPtr<UInstancedStaticMeshComponent> StarsGold;

	UPROPERTY()
	TObjectPtr<UAudioComponent> AmbientAudio;

	void BuildStarfield();
	void ApplySectorBackdrop(const TCHAR* SkyTexPath, const FLinearColor& SkyTint, float Brightness,
	                         const FLinearColor& NebulaA, const FLinearColor& NebulaB,
	                         const FLinearColor& SunColor);
	void ApplyPlanetAppearance(const TCHAR* TexturePath, const TCHAR* CloudTexPath,
	                           float CloudOpacity, float NightStrength, float OceanGloss,
	                           const FLinearColor& RimColor, const FLinearColor& AtmoColor);

	float PulseTime = 0.f;
};
