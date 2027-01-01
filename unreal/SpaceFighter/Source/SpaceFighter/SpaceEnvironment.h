#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceEnvironment.generated.h"

class UAudioComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class UProceduralMeshComponent;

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

    // Capture rings for Mission 14. They share the jump point's portal material.
    static constexpr int32 BeaconCount = 3;
    void SetBeacon(int32 Index, bool bVisible, const FVector& Location, float Radius, FLinearColor Color);

protected:
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaTime) override;

private:
    UPROPERTY(VisibleAnywhere, Category = "Environment")
    TObjectPtr<USceneComponent> Root;

    UPROPERTY(VisibleAnywhere, Category = "Environment")
    TObjectPtr<USceneComponent> CelestialFrame;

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
    TArray<TObjectPtr<UStaticMeshComponent>> BeaconDiscs;

    UPROPERTY()
    TArray<TObjectPtr<UMaterialInstanceDynamic>> BeaconMIDs;

    UPROPERTY(VisibleAnywhere, Category = "Environment")
    TObjectPtr<UStaticMeshComponent> SunCoronaMesh;

    UPROPERTY(VisibleAnywhere, Category = "Environment")
    TObjectPtr<UStaticMeshComponent> FarDust;

    UPROPERTY(VisibleAnywhere, Category = "Environment")
    TArray<TObjectPtr<UInstancedStaticMeshComponent>> StarLayers;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> SkyMID;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> PlanetMID;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> CloudMID;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> AtmosphereMID;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> RingsMID;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> JumpPointMID;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> SunCoronaMID;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> DustMID;

    void BuildStarfield();
    void BuildDebris();
    void UpdateDebris(float Dt, const APlayerCameraManager& Eye);

    UPROPERTY(Transient)
    TObjectPtr<UInstancedStaticMeshComponent> Dust;

    UPROPERTY(Transient)
    TObjectPtr<UAudioComponent> AmbientAudio;

    UPROPERTY(Transient)
    TArray<TObjectPtr<UProceduralMeshComponent>> Rocks;

    UPROPERTY()
    TObjectPtr<UMaterialInstanceDynamic> GrainsMID;
    UPROPERTY()
    TArray<TObjectPtr<UStaticMeshComponent>> Wisps;
    FLinearColor GrainColor = FLinearColor::White;
    struct FRock
    {
        FVector Centre;
        FVector Drift;
        FVector Spin;
        float SpinRate;
    };
    TArray<FRock> Belt;
    TArray<FVector> DustSeeds;
    TArray<FTransform> DustTransforms;
    float DebrisTime = 0.f;


    int32 Sector = 1;
    float PulseTime = 0.f;
};
