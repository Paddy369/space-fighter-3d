#pragma once

#include "CoreMinimal.h"

// Every spoken line of the campaign. tools/build_comms.py reads this table, voices each
// line and writes its length and mouth shapes to CommsTiming.inl. Run it after an edit.
// Ids follow M<mission>_<moment>. A moment without a line stays silent.
enum class ESpeaker : uint8 { Veyra, Oruun, Tiko, Kane, Voss, Rook, Count };

struct FCommsCast
{
    const TCHAR* Key;
    const TCHAR* Name;
    const TCHAR* Role;
    bool bHostile;
};

inline constexpr FCommsCast CommsCast[] = {
    {TEXT("Veyra"), TEXT("COMMANDER VEYRA"), TEXT("KATURI FLIGHT CONTROL"), false},
    {TEXT("Oruun"), TEXT("HIGH ADMIRAL ORUUN"), TEXT("KATURI GRAND FLEET"), false},
    {TEXT("Tiko"), TEXT("TIKO"), TEXT("SICKLE WING LEADER"), false},
    {TEXT("Kane"), TEXT("ADMIRAL KANE"), TEXT("TFS SOVEREIGN"), true},
    {TEXT("Voss"), TEXT("CAPTAIN VOSS"), TEXT("TERRAN CARRIER GROUP"), true},
    {TEXT("Rook"), TEXT("LIEUTENANT ROOK"), TEXT("TERRAN ACE"), true},
};

struct FCommsLine
{
    const TCHAR* Id;
    ESpeaker Speaker;
    const TCHAR* Text;
};

inline constexpr FCommsLine CommsLines[] = {
    {TEXT("M01_Intro"), ESpeaker::Veyra, TEXT("All stations, this is Flight Control. Terran capital ships are in our sky. This is not a drill.")},
    {TEXT("M01_Wave1"), ESpeaker::Veyra, TEXT("Vengeance, you are the last fighter on the line. Stay mobile, and make every shot count.")},
    {TEXT("M01_Wave2"), ESpeaker::Kane, TEXT("Katuri defenders. I am Admiral Kane. Your world burns tonight. Stand aside, and it will be quick.")},
    {TEXT("M01_Wave3"), ESpeaker::Tiko, TEXT("Bombers inbound! Break them up before they reach the city!")},
    {TEXT("M01_Win"), ESpeaker::Veyra, TEXT("They are pulling back. You gave us time, Vengeance. Now we have to use it.")},
    {TEXT("M02_Intro"), ESpeaker::Veyra, TEXT("Sirius Prime is lost. Every ship that can jump must reach the gate.")},
    {TEXT("M02_Wave2"), ESpeaker::Tiko, TEXT("Raiders on the corridor! Keep them off the convoy!")},
    {TEXT("M02_Win"), ESpeaker::Oruun, TEXT("The survivors are through. We will remember this day. So will they.")},
    {TEXT("M03_Intro"), ESpeaker::Oruun, TEXT("This outpost guided their fleet to our home. Put out its lights.")},
    {TEXT("M03_Wave1"), ESpeaker::Tiko, TEXT("Sickle wing is with you. Picket first, then the big one.")},
    {TEXT("M03_Win"), ESpeaker::Tiko, TEXT("Ha! Did you see it go? First one is ours!")},
    {TEXT("M04_Intro"), ESpeaker::Veyra, TEXT("Terran supply ships use this lane. If they starve, we live. Let none of them through.")},
    {TEXT("M04_Wave2"), ESpeaker::Voss, TEXT("This is Captain Voss. Those are unarmed transports! Escorts, close up and protect them!")},
    {TEXT("M04_Win"), ESpeaker::Veyra, TEXT("The lane is closed. Their front line will feel that within days.")},
    {TEXT("M05_Intro"), ESpeaker::Kane, TEXT("You have been busy, little fighter. I left something for you in the dark.")},
    {TEXT("M05_Wave1"), ESpeaker::Veyra, TEXT("It is an ambush! Twinbooms on both sides. Pick one flank and punch through!")},
    {TEXT("M05_Win"), ESpeaker::Tiko, TEXT("We are out. I cannot believe we are out.")},
    {TEXT("M06_Intro"), ESpeaker::Oruun, TEXT("Tarymar shelters what is left of our people. The citadels must hold.")},
    {TEXT("M06_Wave3"), ESpeaker::Kane, TEXT("Battleships forward. Crack those citadels open.")},
    {TEXT("M06_Win"), ESpeaker::Oruun, TEXT("Tarymar stands. Tonight, for the first time, they were the ones who ran.")},
    {TEXT("M07_Intro"), ESpeaker::Veyra, TEXT("Twelve supply ships are bound for Starbase Sixty Nine. We need at least six of them.")},
    {TEXT("M07_Wave2"), ESpeaker::Tiko, TEXT("Twinbooms from the north! They are going straight for the transports!")},
    {TEXT("M07_Win"), ESpeaker::Veyra, TEXT("Supplies are aboard. The fleet can fight again. And this time, we choose where.")},
    {TEXT("M08_Intro"), ESpeaker::Oruun, TEXT("Saturn. Their home system. Show them what a carrier battle feels like.")},
    {TEXT("M08_Wave2"), ESpeaker::Voss, TEXT("Second carrier group, launch everything. They must not reach the inner planets.")},
    {TEXT("M08_Win"), ESpeaker::Tiko, TEXT("Three carriers! Three! Nobody at home will believe me.")},
    {TEXT("M09_Intro"), ESpeaker::Oruun, TEXT("Mars is their shield. Break its three outposts, and Earth lies open.")},
    {TEXT("M09_Wave2"), ESpeaker::Veyra, TEXT("The breach woke their reserve. Twinbooms from the east, watch the crossfire!")},
    {TEXT("M09_Win"), ESpeaker::Veyra, TEXT("The god of war has fallen. Next stop, Earth.")},
    {TEXT("M10_Intro"), ESpeaker::Oruun, TEXT("There it is. The world that burned ours. All ships, attack.")},
    {TEXT("M10_Wave2"), ESpeaker::Voss, TEXT("Home reserve, hold the line! There are nine billion people behind us!")},
    {TEXT("M10_Win"), ESpeaker::Veyra, TEXT("Their fortress is gone. Admiral, what are your orders?")},
    {TEXT("M11_Intro"), ESpeaker::Veyra, TEXT("Long range contacts. Hundreds of them. They called back every fleet they have.")},
    {TEXT("M11_Wave2"), ESpeaker::Kane, TEXT("Both flanks, close in. There is nowhere left to run.")},
    {TEXT("M11_Wave3"), ESpeaker::Oruun, TEXT("This is their last line. Grand Fleet, with me. Break it!")},
    {TEXT("M11_Win"), ESpeaker::Tiko, TEXT("It is so quiet now. Is it really over?")},
    {TEXT("M12_Intro"), ESpeaker::Oruun, TEXT("Apocalypse Outpost. Three times we attacked it. Three times we failed. Not today.")},
    {TEXT("M12_Wave2"), ESpeaker::Kane, TEXT("You came all this way to die at my door. Reserves, warp in.")},
    {TEXT("M12_Win"), ESpeaker::Veyra, TEXT("Both fortresses destroyed. But Kane got away. He left his own people behind.")},
    {TEXT("M13_Intro"), ESpeaker::Veyra, TEXT("Three of our ships never came home. We just picked up their distress calls.")},
    {TEXT("M13_Saved"), ESpeaker::Tiko, TEXT("Drives are back! We owe you one, Vengeance. Forming up on your wing.")},
    {TEXT("M13_Carrier"), ESpeaker::Voss, TEXT("You came back for them. Kane would never do that. I am sorry, pilot. I still have my orders.")},
    {TEXT("M13_Win"), ESpeaker::Veyra, TEXT("Everyone who could be saved is coming home. Well flown.")},
    {TEXT("M14_Intro"), ESpeaker::Veyra, TEXT("Three beacons control the Orion network. Hold the rings, and their gates become ours.")},
    {TEXT("M14_Beacon"), ESpeaker::Oruun, TEXT("The beacon answers to us. Reinforcements are coming through.")},
    {TEXT("M14_Counter"), ESpeaker::Kane, TEXT("You are standing in my doorway. Carrier group, remove them.")},
    {TEXT("M14_Win"), ESpeaker::Veyra, TEXT("The network is ours. And we have found the Sovereign.")},
    {TEXT("M15_Intro"), ESpeaker::Oruun, TEXT("The Sovereign. Kane himself is aboard. He does not leave this system.")},
    {TEXT("M15_Jump"), ESpeaker::Kane, TEXT("Not today, little fighter. Helm, emergency jump!")},
    {TEXT("M15_Wolfpack"), ESpeaker::Tiko, TEXT("Surprise, Admiral! Wolfpack in position. Hit him now!")},
    {TEXT("M15_Win"), ESpeaker::Veyra, TEXT("The Sovereign is breaking up. Wait. One escape pod, heading for the Crown.")},
    {TEXT("M16_Intro"), ESpeaker::Veyra, TEXT("Lantern Station has twelve thousand refugees aboard. Hold for two minutes. Please.")},
    {TEXT("M16_Tugs"), ESpeaker::Tiko, TEXT("Breacher tugs, moving fast! Do not let them dock!")},
    {TEXT("M16_Voss"), ESpeaker::Voss, TEXT("There are children on that station. I will not fire on it. Carrier group, stand down.")},
    {TEXT("M16_Relief"), ESpeaker::Oruun, TEXT("This is the relief fleet. You held the light. Now let us carry it.")},
    {TEXT("M16_Win"), ESpeaker::Veyra, TEXT("All twelve thousand are safe. Every one of them.")},
    {TEXT("M17_Intro"), ESpeaker::Veyra, TEXT("Captain Voss is asking for safe passage. Four thousand people, and Kane wants them all dead.")},
    {TEXT("M17_Link"), ESpeaker::Voss, TEXT("Codes received. I never thought I would be glad to see you, Vengeance.")},
    {TEXT("M17_Traitors"), ESpeaker::Kane, TEXT("Traitors. Every one of them. Burn the Meridian first.")},
    {TEXT("M17_Rook"), ESpeaker::Rook, TEXT("Captain, I had you in my sights. I saw nothing. But Vengeance, you still owe me a duel.")},
    {TEXT("M17_Win"), ESpeaker::Voss, TEXT("We are through. All of us. Now let me show you how the Crown is built.")},
    {TEXT("M18_Intro"), ESpeaker::Oruun, TEXT("The Crown. The last shipyard, and the last fortress. We end the long war here.")},
    {TEXT("M18_Pylon"), ESpeaker::Veyra, TEXT("The first pylon is down! The shield is weakening. Second fleet, go!")},
    {TEXT("M18_Exposed"), ESpeaker::Kane, TEXT("You think this ends with me? Everything I did, I did for Earth!")},
    {TEXT("M18_Armada"), ESpeaker::Voss, TEXT("This is Voss. I have spoken to the armada, and half of it is leaving. Finish Kane, and finish this war.")},
    {TEXT("M18_Win"), ESpeaker::Oruun, TEXT("It is done. Let the guns cool. Let the fires go out. Come home, Vengeance.")},
    {TEXT("M05_Ace"), ESpeaker::Rook, TEXT("So you are the famous Vengeance. I am Rook. Try to keep up.")},
    {TEXT("M05_AceOut"), ESpeaker::Rook, TEXT("Not bad, little fighter. Next time, I will not go easy on you.")},
    {TEXT("M08_Ace"), ESpeaker::Rook, TEXT("Remember me? I have been looking forward to this.")},
    {TEXT("M08_AceOut"), ESpeaker::Rook, TEXT("Engine hit! You got lucky again.")},
    {TEXT("M11_Ace"), ESpeaker::Rook, TEXT("Everyone else, stay back! Vengeance is mine.")},
    {TEXT("M11_AceOut"), ESpeaker::Rook, TEXT("How do you keep doing that? This is not over!")},
    {TEXT("M14_Ace"), ESpeaker::Rook, TEXT("Kane calls you a monster. I think you are just a very good pilot. Show me.")},
    {TEXT("M14_AceOut"), ESpeaker::Rook, TEXT("Maybe Voss is right about you. I need to think.")},
    {TEXT("M18_Home"), ESpeaker::Veyra, TEXT("All ships, this is Flight Control. There is nothing left to intercept. Set course for home.")},
    {TEXT("M18_Peace"), ESpeaker::Voss, TEXT("Two fleets, one heading. I did not think I would live to see it.")},
    {TEXT("M18_Last"), ESpeaker::Tiko, TEXT("Last one through the gate buys the drinks! After you, Vengeance.")},
    {TEXT("M18_Ace"), ESpeaker::Rook, TEXT("One last dance, Vengeance. No running away this time.")},
    {TEXT("M18_AceDown"), ESpeaker::Rook, TEXT("Good flying. Tell Voss, she was right.")},
    {TEXT("M19_Intro"), ESpeaker::Oruun, TEXT("This is the night we lost Sirius Prime. Nobody has ever won it. Show me how long you can hold.")},
    {TEXT("M19_Wave1"), ESpeaker::Veyra, TEXT("Simulation running. First wave, straight ahead.")},
    {TEXT("M19_Carrier"), ESpeaker::Veyra, TEXT("Carrier in this wave. Break its launch bays early.")},
    {TEXT("M19_Help"), ESpeaker::Tiko, TEXT("Mind if we join the simulation? Forming up!")},
    {TEXT("M19_Ace"), ESpeaker::Rook, TEXT("They even simulated me? I am flattered.")},
    {TEXT("M19_AceOut"), ESpeaker::Rook, TEXT("The real one would have won that.")},
    {TEXT("Any_Mines"), ESpeaker::Tiko, TEXT("Mines! Shoot them from a distance, or lure the Terrans in.")},
    {TEXT("Any_Storm"), ESpeaker::Veyra, TEXT("Ion storm ahead. Shields will not hold in there. Not yours, and not theirs.")},
    {TEXT("Any_LowHull"), ESpeaker::Tiko, TEXT("Vengeance, you are on fire! Get out of there!")},
    {TEXT("Any_LowHullB"), ESpeaker::Veyra, TEXT("Your hull is failing. Break off and let the shield recover.")},
    {TEXT("Any_Capital"), ESpeaker::Tiko, TEXT("Scratch one big one!")},
    {TEXT("Any_CapitalB"), ESpeaker::Veyra, TEXT("Capital ship destroyed. Good hit, Vengeance.")},
    {TEXT("Any_CapitalC"), ESpeaker::Oruun, TEXT("Another giant falls. Press the attack.")},
    {TEXT("Any_Attack"), ESpeaker::Tiko, TEXT("Your target, our target. Going in!")},
    {TEXT("Any_AttackB"), ESpeaker::Tiko, TEXT("We see it. All wings, hit that ship!")},
    {TEXT("Any_Cover"), ESpeaker::Tiko, TEXT("Got your back, Vengeance.")},
    {TEXT("Any_CoverB"), ESpeaker::Tiko, TEXT("Covering you. Nobody gets through.")},
    {TEXT("Any_FormUp"), ESpeaker::Tiko, TEXT("Forming up on your wing. Lead the way.")},
    {TEXT("Any_Free"), ESpeaker::Tiko, TEXT("Weapons free! Everyone, pick a target.")},
    {TEXT("Any_OrderDone"), ESpeaker::Tiko, TEXT("Target is gone! What is next?")},
    {TEXT("Any_Defeat"), ESpeaker::Veyra, TEXT("Vengeance? Vengeance, respond. Please, respond.")},
};
