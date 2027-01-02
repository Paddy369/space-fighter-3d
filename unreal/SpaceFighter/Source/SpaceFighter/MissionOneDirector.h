#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FlightSchool.h"
#include "MissionMenu.h"
#include "ShipArchive.h"
#include "ShipCatalog.h"
#include "SpacePowerup.h"
#include "MissionOneDirector.generated.h"

class AAIShip;
class ACameraActor;
class APlayerController;

UENUM(BlueprintType)
enum class EMissionPhase : uint8
{
	IntroCutscene,
	CombatWave1,
	CombatWave2,
	CombatWave3,
	Victory,
	Defeat
};

enum class EBossMove : uint8 { None, Broadside, Shockwave };

enum class EGoalState : uint8 { Active, Done, Failed };

// One line of the objective list. Bonus goals never fail the mission.
struct FMissionGoal
{
	FName Id;
	FString Text;
	EGoalState State = EGoalState::Active;
	bool bBonus = false;
	bool bMark = false;      // Show a marker on the HUD and radar.
	int32 Count = 0, Needed = 0;
	float TimeLeft = -1.f;   // Seconds, or negative without a limit.
	float Progress = -1.f;   // 0-1, or negative without a bar.
	TWeakObjectPtr<AAIShip> Ship;
	FVector Where = FVector::ZeroVector;
};

struct FWarpBeacon
{
	FString Name;
	FVector Where = FVector::ZeroVector;
	float Hold = 0.f;
	bool bOurs = false;
	bool bContested = false;
};

namespace FlightDisplay { class FDisplay; }

UCLASS()
class SPACEFIGHTER_API AMissionOneDirector : public AActor
{
	GENERATED_BODY()

public:
	AMissionOneDirector();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 CurrentMission = 1;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	EMissionPhase Phase = EMissionPhase::IntroCutscene;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	FString MissionTitle;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	FString CaptionTitle;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	FString CaptionBody;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	FString ObjectiveText;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 Score = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 Kills = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 PlayerKills = 0;
	const TMap<int32, FString>& GetGrades();
	class UCampaignRecord* LoadRecord();
	TArray<int32> NewMedals; // Won in the last battle, see Career.h.
	FString GetBossWarning() const; // Empty unless a boss attack is on its way.
	bool IsEpilogue() const { return EpilogueTime >= 0.f; }
	bool IsInterlude() const { return InterludeTime >= 0.f; }
	float GetEpilogueTime() const { return EpilogueTime; }

	float MissionElapsedSec = 0.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 InitialAllies = 5;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 EscapedAllies = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 TransportsTotal = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 TransportsDestroyed = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 TransportsEscaped = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 SuppliesTotal = 12;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 SuppliesDelivered = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 SuppliesLost = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	int32 MaxSuppliesLost = 6;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	FString StationGroupLabel;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	bool bFinaleActive = false;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	FVector JumpPointLocation = FVector(46000.f, 22000.f, 0.f);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Mission")
	FVector BaseLocation = FVector(-18000.f, -10000.f, 0.f);

	UFUNCTION(BlueprintCallable, Category = "Mission")
	void StartMission(int32 MissionNumber);

	UFUNCTION(BlueprintCallable, Category = "Mission")
	void SkipIntro();

	UFUNCTION(BlueprintCallable, Category = "Mission")
	void RestartMission();

	void OpenMissionMenu();

	AAIShip* SpawnCarrierCraft(AAIShip* Carrier, FName CraftKey, const FVector& Location, const FRotator& Rotation);
	AAIShip* GetAce() const;
	void NotifyAceBeaten(AAIShip* Rook);
	void NotifyPartBroken(const AAIShip* Ship, const struct FShipPart& Part, bool bPilot);
	void NotifyShipDestroyed(AAIShip* Ship);
	void NotifyShipEscaped(AAIShip* Ship);
	void NotifyEnemyTransportEscaped(AAIShip* Ship);
	void NotifySupplyDelivered(AAIShip* Ship);
	void NotifyPlayerDestroyed();
	void AddPickupScore(int32 Points) { Score += Points; }

	// Short-lived score and pickup text in the world.
	struct FFloatText
	{
		static constexpr float Life = 1.25f;
		FVector Where;
		FString Text;
		FLinearColor Hue;
		float Born;
	};
	void AddFloat(const FVector& Where, const FString& Text, FLinearColor Hue);
	const TArray<FFloatText>& GetFloats() const { return Floats; }
	int32 GetChain() const { return Chain; }
	float GetChainFraction() const;
	float GetChainMultiplier() const { return FMath::Min(3.f, 1.f + .25f * (Chain - 1)); }
	int32 BestChain = 0;

	bool IsCutsceneActive() const { return Phase == EMissionPhase::IntroCutscene || Phase == EMissionPhase::Victory || Phase == EMissionPhase::Defeat; }
	bool IsOpeningMenu() const { return bOpeningMenu; }
	int32 GetMissionSelection() const { return MissionSelection; }
	MissionMenu::EPage GetMenuPage() const { return MenuPage; }
	void DrawArchive(FlightDisplay::FDisplay& D, FVector2D Centre, FVector2D Mouse) const;
	FVector2D GetMenuCursor() const { return MenuCursor; }
	bool HasMissionSave(int32 Number) const { return SavedMissions.Contains(Number); }
	FString GetMissionRosterSummary(int32 Number) const;
	int32 GetReturningCount() const { return ReturningHulls.Num(); }
	int32 GetReserveCount() const { return Reserve.Num(); }
	const TArray<FMissionGoal>& GetGoals() const { return Goals; }
	// What the pilot flew this mission with, and what a victory offers.
	TArray<FName> GetRefits() const { return Refits.FindRef(CurrentMission); }
	const TArray<int32>& GetRefitOffer() const { return RefitOffer; }
	int32 GetRefitChoice() const { return RefitChoice; }
	const class UEndlessRecord* GetEndlessRecord();
	FString GetGrade(int32 Mission) const; // Empty until the mission is won.
	int32 CountTopGrades() const;
	bool HasPassedSchool() const;
	int32 GetPilotHull() const; // See PilotHulls.h.
	void CyclePilotHull();
	const class UEndlessRecord* PeekEndlessRecord() const { return EndlessRecord; }
	int32 GetEndlessPlace() const { return EndlessPlace; }
	const class UCustomBattleSetup* GetBattle() const { return Battle; }
	int32 GetBattleSector() const;
	int32 GetBattleRow() const { return bBattleSetup ? BattleRow : INDEX_NONE; } // None while the list has the focus.
	const FlightSchool::FState& GetSchool() const { return School; }
	const TArray<FWarpBeacon>& GetBeacons() const { return Beacons; }
	int32 GetAliveAlliesCount() const;
	int32 GetAliveHostilesCount() const;
	int32 GetAliveEnemyTransportsCount() const;
	FString DebriefFleet, MissionGrade;
    int32 StartKills = 0, StartPlayerKills = 0;
    FString StationAlert;
    float StationAlertUntil = 0.f;
    AAIShip* GetBossOutpost() const;
	void GetObjectiveStationSummary(int32& OutAlive, int32& OutTotal, float& OutHealthPct, FString& OutLabel) const;

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	AAIShip* SpawnAce(const FVector& Where, float Hull, float Shield, bool bFlees);
	void UpdateAce();
	FVector ObjectiveCentre() const; // Where the pilot is, in the plane.
	TWeakObjectPtr<AAIShip> Ace;
	bool bAceCame = false;
	void Story(const TCHAR* Moment, float Delay = .5f) const; // Speaks M<mission>_<Moment> from CommsScript.h.
	EMissionPhase StoryPhase = EMissionPhase::IntroCutscene;
	void CloseMissionMenu(bool bLaunch);
	TArray<FFloatText> Floats;
	static constexpr float ChainSeconds = 4.f;
	int32 Chain = 0;
	float ChainUntil = 0.f;
	bool bLaunched = false;
	void UpdateMissionMenu(APlayerController& PC);
	int32 MissionSelection = 0;
	bool bReturnToPause = false;
	bool bOpeningMenu = false;
	FVector2D MenuCursor = FVector2D(-2000, -2000);
	TSet<int32> SavedMissions;
	TMap<int32, FString> SavedRosterLabels;
	int32 LastMenuClickMission = 0;
	double LastMenuClickTime = 0.0;
	bool bHasAmmoSnapshot = false;
	int32 SavedBeamAmmo = 0;
	int32 SavedBoltAmmo = 0;
	int32 SavedRocketAmmo = 0;

	struct FTricklePoolEntry
	{
		FName Key;
		int32 Weight = 100;
	};

	struct FTrickleStage
	{
		TArray<FTricklePoolEntry> AddedShips;
		float MinIntervalSec = 2.8f;
		float MaxIntervalSec = 3.8f;
		int32 MaxGroupSize = 1;
		float StageDurationSec = 15.f; // 0 = indefinite until mission condition stops trickle
		FString BannerTitle;
		FString BannerBody;
		FString ObjectiveLabel;
	};

	struct FQueuedArrival
	{
		FName Key;
		FVector Location = FVector::ZeroVector;
		FRotator Rotation = FRotator::ZeroRotator;
		float Delay = 0.f;
		bool bTransport = false;
	};

	struct FDropWeight
	{
		EPowerupType Type;
		int32 Weight = 100;
	};

	static FVector RS2SectorPos(float U, float V);
	void ResetTrickleSpawner();
	void ConfigureMissionDropTable(int32 MissionNumber);
	void TryDropPowerup(const AAIShip* DestroyedEnemy);
	void BeginTrickleMission(uint8 EdgeMask, const TArray<FTrickleStage>& Stages, bool bTransportOnly = false);
	void EnterTrickleStage(int32 StageIndex, bool bSetPhase = true);
	void UpdateTrickleSpawner(float Dt);
	FVector PickTrickleSpawnPoint(uint8 EdgeMask) const;
	FName RollTrickleShip() const;

	void SaveFleet();
	void SetupEndless();
	void SaveRecord();
	void CloseCareerBattle(bool bVictory, bool bBonus);
	void RecordGrade();
	UPROPERTY()
	TObjectPtr<class UCampaignRecord> CampaignRecord;
	UPROPERTY()
	TArray<TObjectPtr<class UStaticMesh>> FleetHulls; // Keeps the hulls of the mission loaded.
	void UpdateElites(float Dt); // Elites.cpp
	void RewardElite(const AAIShip& Ship);
	float EliteClock = 0.f, EliteRest[3] = {}; // By kind.
	void StartEndlessWave();
	void UpdateEndless(float Dt);
	void EndEndless();
	UPROPERTY()
	TObjectPtr<class UEndlessRecord> EndlessRecord;
	int32 EndlessWave = 0, EndlessShips = 0, EndlessPlace = INDEX_NONE;
	float EndlessBreak = 0.f;
	void WriteCheckpoint(int32 Mission);
	void ChooseRefit(int32 Index);
	void UpdateRefitChoice(const class APlayerController& PC);
	TMap<int32, TArray<FName>> Refits; // By the mission they are taken into.
	TArray<int32> RefitOffer;
	int32 RefitChoice = 0;
	void RestoreFleet();
	void DeployVeterans();
	FString FleetSlotPrefix = TEXT("FleetForMission");
	TMap<int32, TArray<FName>> Checkpoints;
	TArray<FName> ReturningHulls;
	TArray<FName> JumpedHulls;
	void ClearAllShips();
	AAIShip* SpawnFleetShip(FName Key, EShipFaction Faction, const FVector& Location, const FRotator& Rotation,
	                        bool bCutscene, bool bAlliedObjective = false, const FString& Callsign = TEXT(""), bool bFromBay = false);
	void SpawnSupplyPair();
	void SetupMissionCombat(int32 MissionNumber, bool bStartCombatPhase = true);
	void FinishIntroIntoCombat();
	void StartM1Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM2Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM4Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM5Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM6Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM7Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM8Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM9Reinforcements();
	void StartM10Reinforcements();
	void StartM11Wave(int32 WaveNumber, bool bSetPhase = true);
	void StartM12Reinforcements(int32 WaveNumber);
	void UpdateM1Intro(float Dt);
	void UpdateM2Intro(float Dt);
	void UpdateM3Intro(float Dt);
	void UpdateM4Intro(float Dt);
	void UpdateM5Intro(float Dt);
	void UpdateM6Intro(float Dt);
	void UpdateM7Intro(float Dt);
	void UpdateM8Intro(float Dt);
	void UpdateM9Intro(float Dt);
	void UpdateM10Intro(float Dt);
	void UpdateM11Intro(float Dt);
	void UpdateM12Intro(float Dt);
	void UpdateM10Finale(float Dt);

	// Turns in Missions 3, 6 and 9 (SecondActs.cpp)
	void UpdateSecondAct(float Dt);
	void UpdateCourier();
	void UpdateShuttles();
	void UpdateAres(float Dt);
	bool IsAresAiming() const; // At the pilot.
	void RunTimeline();

	// Mission 17 (SafePassage.cpp)
	static constexpr int32 SafePassage = 17;
	void SetupSafePassage();
	// FirstContact.cpp, up to the last mission. Visual C++ wants each constant on its own in an exported class.
	static constexpr int32 Garden = 19;
	static constexpr int32 Hollow = 20;
	void SetupFirstContact();
	void LoadFleetHulls(bool bEveryone);
	void UpdateFirstContact(float Dt);
	void UpdateGarden();
	void UpdateHollow();
	void SpawnSeeds(const FVector& From);
	void UpdateSafePassage(float Dt);
	bool GetLinkPoint(const FVector& From, FVector& Out) const;
	TWeakObjectPtr<AAIShip> Meridian;

	// Custom battle (CustomBattle.cpp). It shares the waves of EndlessMode.cpp.
	static void BuyShips(EShipFaction Side, int32 Budget, int32 Wave, int32 Kinds, TArray<const TCHAR*>& Ships);
	FVector SpawnWave(EShipFaction Side, const TArray<const TCHAR*>& Ships, int32 MinGroups);
	bool CountWave();
	class UCustomBattleSetup* LoadBattle();
	bool UpdateBattleSetup(APlayerController& PC);
	void SetupBattle();
	void StartBattleWave();
	void UpdateBattle(float Dt);
	UPROPERTY()
	TObjectPtr<class UCustomBattleSetup> Battle;
	bool bBattleSetup = false;
	int32 BattleRow = 0;

	// Ship archive (ShipArchive.cpp), a page of the mission chooser.
	void ShowMenuPage(MissionMenu::EPage Page);
	bool UpdateArchive(APlayerController& PC);
	void PoseArchive(float Dt);
	MissionMenu::EPage MenuPage = MissionMenu::EPage::Map;
	ShipArchive::FState Archive;
	bool bTurningShip = false;
	UPROPERTY()
	TObjectPtr<class AStaticMeshActor> ArchiveShip;

	// Flight school (FlightSchool.cpp)
	FlightSchool::FState School;
	void SetupSchool();
	void UpdateSchool(float Dt);
	void StartLesson(FlightSchool::EStep Step);
	void RetrySchool();
	void KeepDrones(int32 Number);

	// Missions 13-18 (LateMissions.cpp)
	struct FTimedEvent { float At; TFunction<void()> Run; };
	static FVector GetLateMissionBase(int32 Mission);
	static const TCHAR* GetLateMissionArrival(int32 Mission);
	void ResetScript();
	void UpdateBossAttacks(float Dt);
	void TickBossAttack(AAIShip& Boss, float Dt);
	EBossMove BossMove = EBossMove::None;
	float BossClock = 0.f;
	FVector BossOrigin = FVector::ZeroVector, BossAim = FVector::ForwardVector;
	bool BossWave = false, bBossHit = false;
	void AddBonusGoal();
	void StartInterlude();
	void UpdateInterlude(float Dt);
	void EndInterlude();
	float InterludeTime = -1.f; // Negative when no scene is playing.
	TArray<TWeakObjectPtr<AAIShip>> InterludeFleet;
	void StartEpilogue();
	void UpdateEpilogue(float Dt);
	void EndEpilogue();
	float EpilogueTime = -1.f; // Negative when the ending is not playing.
	int32 EpilogueStep = 0;
	TArray<FName> Homeward;
	TArray<TWeakObjectPtr<AAIShip>> EpilogueFleet;
	TArray<FVector> EpilogueOffsets;
	void UpdateBonusGoal(float Dt);
	void ScoreBonusKill(const AAIShip* Ship, bool bPilot);
	bool CloseBonusGoal(bool bVictory);
	int32 BonusLosses = 0;
	FMissionGoal& AddGoal(FName Id, const FString& Text, bool bBonus, int32 Needed = 0, float Seconds = -1.f);
	FMissionGoal* FindGoal(FName Id);
	void ResolveGoal(FName Id, bool bDone);
	void Announce(const FString& Title, const FString& Body, const FString& Objective = FString());
	void After(float Seconds, TFunction<void()> Event);
	TArray<AAIShip*> WarpGroup(EShipFaction Side, const TArray<const TCHAR*>& Keys, const FVector& Centre, const FVector& Toward);
	int32 CallReserve(int32 Number, const FVector& Where, const FVector& Toward);
	int32 CountFleet() const;
	AAIShip* SpawnStranded(const TCHAR* Key, const TCHAR* Name, const FVector& Where);
	void SpawnTenders(const FVector& Where);
	void SpawnTugs(int32 Number, const TCHAR* Name, const FVector& From, const FVector& Station);
	void OnTransportDocked(AAIShip* Tug);
	void SetupLateMission(bool bStartCombatPhase);
	void UpdateLateIntro(float Dt);
	void UpdateLateMission(float Dt);
	void TickBeacons(float Dt);
	void OnBeaconTaken(int32 Index);
	void UpdateRescue(float Dt);
	void UpdateBeacons(float Dt);
	void UpdateHunt(float Dt, bool bEscaped);
	void UpdateLastStand(float Dt, bool bReliefDue);
	void UpdateCrown(float Dt);
	void WinLateMission(const FString& Title);
	void WithdrawEscorts(int32 Number);
	float GoalGrade() const;
	TArray<FMissionGoal> Goals;
	TArray<FWarpBeacon> Beacons;
	TArray<FTimedEvent> Timeline;
	TArray<FName> Reserve; // Veterans waiting for a call. They survive a victory.
	TArray<TWeakObjectPtr<AAIShip>> Marks;
	int32 Act = 0, RaidCount = 0;
	float ActTime = 0.f, RaidTimer = 0.f, ReserveDelay = 0.f;
	void UpdateCombat(float Dt);
	void UpdateEndOrbit(float Dt);
	void SetOverheadCamera(const FVector& Focus, float Height);
	void EnterEndPhase(EMissionPhase EndPhase, const FString& Title, const FString& Body);
	void UpdateSelfReview(float Dt);
#if WITH_EDITOR
	void CheckFlight(float Dt);
	const TCHAR* CheckModes(float Dt, bool& bDone);
	bool bSawEnemyFire = false;
	bool bSawTwinLaser = false;
    float LastReviewKillTime = 0.f;
    int32 LastReviewKills = 0;
	uint8 ElevatedFactions = 0;
	uint8 RoundMask = 0;
	int32 ExpectedVeterans = 0;
#endif
	void UpdateSelfReviewCampaign(float Dt);
	void UpdateEffectsReview(float Dt);
	void UpdateProjectileReview(float Dt);
	void UpdateCommsReview(float Dt);
	void UpdatePartsReview(float Dt);
	const TCHAR* CheckElites();
	const TCHAR* CheckParts();
	const TCHAR* CheckRockContact(); // These three are in RockCheck.cpp.
	void BeginRockCheck();
	bool CheckRocks(FString& Broken);
	void UpdateInstrumentReview(float Dt);
	void UpdateFleetReview(float Dt);
	void RecordReviewShotTelemetry(const FString& Filename, const FString& CameraLabel);
	void WriteReviewTelemetry();
	void FinishSelfReview();

	UPROPERTY()
	TObjectPtr<ACameraActor> CutsceneCamera;

	FString CombatTitle;
	FString CombatBody;
	TArray<TWeakObjectPtr<AAIShip>> InvasionLine;
	TArray<TWeakObjectPtr<AAIShip>> DefenseLine;
	TArray<TWeakObjectPtr<AAIShip>> RamWing;
	TArray<TWeakObjectPtr<AAIShip>> CutsceneShips;
	TArray<TWeakObjectPtr<AAIShip>> AlliedShips;
	TArray<TWeakObjectPtr<AAIShip>> HostileShips;
	TArray<TWeakObjectPtr<AAIShip>> ObjectiveStations;
	TWeakObjectPtr<AAIShip> BossOutpost;

	float PhaseTime = 0.f;
	float WaveTime = 0.f;
	float DispatchTimer = 0.f;
	float FinaleExplosionTimer = 0.f;
	int32 DispatchedCount = 0;

	bool bFlagA = false;
	bool bFlagB = false;
	bool bFlagC = false;
	bool bFlagD = false;
	bool bReinforcementsReady = false;
	bool bAllEscapedNotice = false;
	bool bAlmostClearShown = false;

	// RS2-faithful timed trickle spawner state (used by Missions 1, 2, 4, 5, 6).
	bool bTrickleActive = false;
	bool bTrickleFinished = false;
	bool bTrickleTransports = false;
	uint8 TrickleEdgeMask = 0;
	int32 TrickleStageIndex = 0;
	float TrickleStageElapsed = 0.f;
	float TrickleNextSpawnTimer = 0.f;
	TArray<FTrickleStage> TrickleStages;
	TArray<FTricklePoolEntry> ActiveTricklePool;
	TArray<FQueuedArrival> PendingArrivals;

	// RS2 per-mission powerup drop table + pity counter.
	float MissionDropChance = 0.25f;
	int32 KillsSinceLastDrop = 0;
	TArray<FDropWeight> MissionDropPool;

	// Automated -SelfReview storyboard & telemetry runner.
	bool bSelfReviewMode = false;
	bool bRecordingMix = false;
	bool bCaptureFrames = false;
	int32 CaptureFrameIndex = 0;
	FString ReviewOutDir;
	FString ReviewSuite = TEXT("core");
	int32 ReviewStep = 0;
	int32 ReviewStage = 0; // 0 = setup, 1 = settle before shot, 2 = wait after screenshot
	int32 ReviewFramesLeft = 0;
	float ReviewTimeSum = 0.f;
	int32 ReviewFrameCount = 0;
	int32 ArmadaReviewFrames = 0;
	float ReviewAltitudeExcessCm = 0.f;
	bool bCutscenePhaseBugDetected = false;
	TArray<FString> ReviewShotJsonEntries;
};
