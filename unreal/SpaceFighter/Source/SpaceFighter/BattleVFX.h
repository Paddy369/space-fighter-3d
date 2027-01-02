#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "BattleVFX.generated.h"

class AFighterProjectile;
class UStaticMeshComponent;
struct FBattleVisuals;
enum class EShotStyle : uint8;

// One renderer per game world. Shots own the simulation, and a trail can
// dissipate for a few frames after its source actor has been destroyed.
UCLASS()
class UBattleVFX : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Deinitialize() override;

    void TraceRound(AFighterProjectile* Shot, FLinearColor Color, float Scale);
    void AttachEngines(UStaticMeshComponent* Hull, FLinearColor Color, float Scale);
    void CutEngine(UStaticMeshComponent* Hull, FName Socket);
    void Throttle(UStaticMeshComponent* Hull, float Power, bool bBoost, float Strafe = 0.f);
    // Each weapon leaves the barrel in its own way. Drift carries the flash along with the ship.
    void Muzzle(FVector Origin, FVector Heading, FLinearColor Color, float Scale, EShotStyle Style, FVector Drift);
    void BayFlare(FVector Origin, FLinearColor Color, float Alpha);
    void BeamCharge(FVector Origin, FVector Aim, float Alpha);
    void EmitRcsJet(FVector Origin, FVector Direction, float Scale);
    void WarpFlare(FVector Origin, FLinearColor Color);
    void Ring(FVector Centre, float Radius, FLinearColor Color, float Width); // For one frame.
    void AimLine(FVector From, FVector To, FLinearColor Color);                // For one frame.
    void Lightning(FVector From, FVector To, FLinearColor Color);
    void BeamSparks(FVector Origin, FVector Normal);
    // A round meeting a ship: cells light up on a shield, hot metal flies off a hull.
    // Drift carries the mark along with the ship.
    void Strike(FVector Origin, FVector Normal, FLinearColor Color, float Scale, bool bShield, FVector Drift);
    // Lights the cells of a struck shield on the hull mesh itself.
    void ShieldSkin(UStaticMeshComponent* Hull, FVector Contact, FLinearColor Color, bool bFails);
    // Torn splinters that tumble away with a glowing edge and cool down.
    void Wreckage(FVector Origin, FVector Drift, FLinearColor Paint, float HullLength);
    void Impact(FVector Origin, FLinearColor Color, float Scale, bool bExplosion = false);

private:
    void Render(UWorld* World, ELevelTick TickType, float Dt);
    TSharedPtr<FBattleVisuals> State;
    FDelegateHandle DrawHandle;
};
