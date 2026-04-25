# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════╗
║          DRAW — Jeu de Cartes Sans Doublon           ║
╚══════════════════════════════════════════════════════╝

Règles :
  • Les cartes vont de 1 à 10.  Carte N = N points, N exemplaires dans le paquet.
  • À son tour, un joueur peut :
      [1] Piocher 1 carte  — si doublon avec sa main → Bust (perd sa main !)
      [3] Piocher 3 cartes — 1 doublon = défaussé · 2+ doublons = BUST (perd sa main !)
      [P] Passer           — ne rien piocher
  • La manche se termine quand plus personne ne veut piocher OU le paquet est vide.
  • Le joueur avec le plus de points gagne la manche.
"""

from __future__ import annotations
import random
from typing import List, Tuple, Optional
import os
import time

# ── ANSI colors ──────────────────────────────────────────────────────────────

RESET  = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"

# Text colors
BLACK  = "\033[30m"
RED    = "\033[31m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
BLUE   = "\033[34m"
MAGENTA= "\033[35m"
CYAN   = "\033[36m"
WHITE  = "\033[37m"

# Bright variants
BRED   = "\033[91m"
BGREEN = "\033[92m"
BYELLOW= "\033[93m"
BBLUE  = "\033[94m"
BMAGENTA="\033[95m"
BCYAN  = "\033[96m"
BWHITE = "\033[97m"

# Background colors
BG_BLACK  = "\033[40m"
BG_RED    = "\033[41m"
BG_GREEN  = "\033[42m"
BG_YELLOW = "\033[43m"
BG_BLUE   = "\033[44m"
BG_MAGENTA= "\033[45m"
BG_CYAN   = "\033[46m"
BG_WHITE  = "\033[47m"

PLAYER_COLORS = [BBLUE, BGREEN, BYELLOW, BMAGENTA, BCYAN, BRED]

# ── Card rendering ────────────────────────────────────────────────────────────

def card_color(value: int) -> str:
    """Returns a color based on card value (higher = warmer)."""
    palette = [BLUE, CYAN, BGREEN, GREEN, BYELLOW, YELLOW, BMAGENTA, MAGENTA, BRED, RED]
    return palette[value - 1]

def render_card(value: int, width: int = 5) -> List[str]:
    """Returns a list of strings representing a card (mini ASCII art)."""
    c = card_color(value)
    label = str(value).center(width - 2)
    top    = f"{c}┌{'─' * (width - 2)}┐{RESET}"
    mid    = f"{c}│{BOLD}{label}{RESET}{c}│{RESET}"
    bot    = f"{c}└{'─' * (width - 2)}┘{RESET}"
    return [top, mid, bot]

def render_hand(hand: List[int], label: str = "", highlight: Optional[List[int]] = None) -> None:
    """Prints a sorted hand of cards side by side."""
    if not hand:
        print(f"  {DIM}(aucune carte){RESET}")
        return
    highlight = highlight or []
    sorted_hand = sorted(hand)
    rows = [[], [], []]
    for v in sorted_hand:
        lines = render_card(v)
        # Highlight newly drawn cards
        if v in highlight:
            lines = [f"{BYELLOW}{l}{RESET}" if i == 0 or i == 2
                     else f"{BYELLOW}{l}{RESET}" for i, l in enumerate(lines)]
        for i, line in enumerate(lines):
            rows[i].append(line)
    if label:
        print(f"  {BOLD}{label}{RESET}")
    for row in rows:
        print("  " + " ".join(row))

def render_card_inline(value: int) -> str:
    """Single-line card representation."""
    c = card_color(value)
    return f"{c}{BOLD}[{value}]{RESET}"

# ── Game logic ────────────────────────────────────────────────────────────────

def build_deck() -> List[int]:
    """Build a deck: card N appears N times (55 cards total)."""
    deck = []
    for n in range(1, 11):
        deck.extend([n] * n)
    random.shuffle(deck)
    return deck

def hand_score(hand: List[int]) -> int:
    return sum(hand)

def draw_one(deck: List[int], hand: List[int]) -> Tuple[Optional[int], bool, Optional[int]]:
    """
    Draw 1 card.
    Returns (card_drawn, bust, bust_card).
    bust=True if the card is already in hand.
    """
    if not deck:
        return None, False, None
    card = deck.pop()
    if card in hand:
        return card, True, card
    return card, False, None

def draw_three(deck: List[int], hand: List[int]) -> Tuple[List[int], List[int]]:
    """
    Draw up to 3 cards.
    Returns (kept, discarded).
    Duplicates (with hand or between drawn cards) are discarded.
    """
    drawn = []
    for _ in range(min(3, len(deck))):
        drawn.append(deck.pop())

    kept = []
    discarded = []
    seen = set(hand)          # cards already in hand
    drawn_seen = set()        # to catch duplicates within the 3 drawn

    for card in drawn:
        if card in seen or card in drawn_seen:
            discarded.append(card)
        else:
            drawn_seen.add(card)
            kept.append(card)

    return kept, discarded

# ── UI helpers ────────────────────────────────────────────────────────────────

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def print_header():
    print(f"""
{BG_BLUE}{BWHITE}{BOLD}  ╔══════════════════════════════════════════════╗  {RESET}
{BG_BLUE}{BWHITE}{BOLD}  ║   🃏  DRAW — Jeu de Cartes Sans Doublon  🃏   ║  {RESET}
{BG_BLUE}{BWHITE}{BOLD}  ╚══════════════════════════════════════════════╝  {RESET}
""")

def print_separator(char="─", width=52):
    print(f"{DIM}{char * width}{RESET}")

def print_scoreboard(players: list[dict], round_num: int):
    print(f"\n{BOLD}{BYELLOW}  ══ Tableau des scores (Manche {round_num}) ══{RESET}")
    sorted_players = sorted(players, key=lambda p: p["total_score"], reverse=True)
    for i, p in enumerate(sorted_players):
        medal = ["🥇", "🥈", "🥉"][i] if i < 3 else "  "
        c = PLAYER_COLORS[p["id"] % len(PLAYER_COLORS)]
        print(f"  {medal} {c}{BOLD}{p['name']:<12}{RESET}  "
              f"Manche: {BYELLOW}{p['round_score']:>3} pts{RESET}  "
              f"Total:  {BGREEN}{p['total_score']:>4} pts{RESET}")
    print()

def print_deck_status(deck: list[int]):
    count = len(deck)
    bar_len = 30
    filled = int(bar_len * count / 55)
    bar = f"{GREEN}{'█' * filled}{DIM}{'░' * (bar_len - filled)}{RESET}"
    print(f"  {DIM}Paquet :{RESET} [{bar}] {BOLD}{count}/55{RESET} cartes")

def ask_action(player: dict, deck: list[int]) -> str:
    """Prompt the current player for their action."""
    c = PLAYER_COLORS[player["id"] % len(PLAYER_COLORS)]
    print(f"\n  {c}{BOLD}Tour de {player['name']}{RESET} "
          f"— Score manche : {BYELLOW}{BOLD}{player['round_score']} pts{RESET}\n")

    can_draw = len(deck) > 0
    options = []
    if can_draw:
        options.append(f"  {BBLUE}[1]{RESET} Piocher {BOLD}1 carte{RESET}")
        if len(deck) >= 1:
            n = min(3, len(deck))
            options.append(f"  {BMAGENTA}[3]{RESET} Piocher {BOLD}{n} carte(s){RESET} "
                           f"(1 doublon = défaussé · 2+ doublons = {BRED}BUST{RESET})")
    options.append(f"  {BGREEN}[P]{RESET} Passer (ne pas piocher)")

    for o in options:
        print(o)
    print()

    valid = {"p", "passer"}
    if can_draw:
        valid.update({"1"})
        valid.update({"3"})

    while True:
        try:
            choice = input(f"  {c}▶ Votre choix :{RESET} ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return "p"
        if choice in valid:
            return choice
        print(f"  {RED}Choix invalide. Entrez 1, 3 ou P.{RESET}")

def animate_draw(cards: list[int], label="Pioche"):
    """Show drawn cards one by one with a small delay."""
    print(f"\n  {BOLD}{label} :{RESET}")
    for card in cards:
        c = card_color(card)
        print(f"    {c}{'▓' * 5}{RESET}", end="", flush=True)
        time.sleep(0.3)
        print(f"\r    {render_card_inline(card)} → Carte {BOLD}{card}{RESET} ({card} pt{'s' if card > 1 else ''})")

# ── Round logic ───────────────────────────────────────────────────────────────

def play_round(players: list[dict], round_num: int):
    """Play one full round. Updates player['round_score'] and player['total_score']."""
    deck = build_deck()

    # Reset round state
    for p in players:
        p["hand"] = []
        p["round_score"] = 0
        p["passed"] = False
        p["bust"] = False

    print_separator("═")
    print(f"  {BOLD}{BYELLOW}🎴  Manche {round_num} — En avant !{RESET}")
    print_separator("═")
    time.sleep(0.5)

    active_count = len(players)

    while True:
        # Check if all players have passed or are bust, or deck empty
        active_count = sum(1 for p in players if not p["passed"] and not p["bust"])
        if active_count == 0 or not deck:
            break

        for player in players:
            if player["passed"] or player["bust"]:
                continue
            if not deck:
                print(f"\n  {BRED}Le paquet est vide !{RESET}")
                break

            # ── Display current state ────────────────────────────────
            clear()
            print_header()
            print_scoreboard(players, round_num)
            print_deck_status(deck)
            print_separator()

            c = PLAYER_COLORS[player["id"] % len(PLAYER_COLORS)]
            print(f"\n  {c}{BOLD}Main de {player['name']} :{RESET}")
            render_hand(player["hand"])
            print()

            # ── Get action ───────────────────────────────────────────
            action = ask_action(player, deck)

            if action == "1":
                # Draw 1 card
                card, bust, _ = draw_one(deck, player["hand"])
                if card is None:
                    print(f"\n  {BRED}Plus de cartes !{RESET}")
                    player["passed"] = True
                elif bust:
                    animate_draw([card], "Pioche")
                    print(f"\n  {BRED}{BOLD}💥 BUST ! La carte {card} est déjà dans votre main !{RESET}")
                    print(f"  {RED}Vous perdez toutes vos cartes et vos points de cette manche.{RESET}")
                    player["hand"] = []
                    player["round_score"] = 0
                    player["bust"] = True
                    time.sleep(2)
                else:
                    animate_draw([card], "Pioche")
                    player["hand"].append(card)
                    player["round_score"] = hand_score(player["hand"])
                    print(f"\n  {BGREEN}✔ Carte {render_card_inline(card)} ajoutée ! "
                          f"Score manche : {BOLD}{player['round_score']} pts{RESET}")
                    time.sleep(1.2)

            elif action == "3":
                # Draw 3 cards
                kept, discarded = draw_three(deck, player["hand"])
                animate_draw(kept + discarded, "Pioche (3 cartes)")

                if discarded:
                    print(f"\n  {BRED}Défaussé :{RESET} " +
                          " ".join(render_card_inline(v) for v in discarded))

                if len(discarded) >= 2:
                    # BUST : 2 doublons ou plus
                    print(f"\n  {BRED}{BOLD}💥 BUST ! {len(discarded)} doublons dans votre pioche !{RESET}")
                    print(f"  {RED}Vous perdez toutes vos cartes et vos points de cette manche.{RESET}")
                    player["hand"] = []
                    player["round_score"] = 0
                    player["bust"] = True
                    time.sleep(2)
                else:
                    if kept:
                        print(f"  {BGREEN}Gardé    :{RESET} " +
                              " ".join(render_card_inline(v) for v in kept))
                        player["hand"].extend(kept)
                        player["round_score"] = hand_score(player["hand"])
                        print(f"\n  {BGREEN}Score manche : {BOLD}{player['round_score']} pts{RESET}")
                    else:
                        print(f"\n  {DIM}Aucune nouvelle carte gardée.{RESET}")
                    time.sleep(1.5)

            else:
                # Pass
                player["passed"] = True
                print(f"\n  {DIM}{player['name']} passe.{RESET}")
                time.sleep(0.8)

        # Re-check after full round of turns
        active_count = sum(1 for p in players if not p["passed"] and not p["bust"])
        if active_count == 0:
            break

    # ── End of round ─────────────────────────────────────────────────────────
    clear()
    print_header()
    print_separator("═")
    print(f"  {BOLD}{BYELLOW}🏁  Fin de la Manche {round_num}{RESET}")
    print_separator("═")

    for p in players:
        p["total_score"] += p["round_score"]

    # Find winner(s)
    max_score = max(p["round_score"] for p in players)
    winners = [p for p in players if p["round_score"] == max_score]

    print(f"\n{BOLD}  Résultats de la manche :{RESET}\n")
    for p in sorted(players, key=lambda x: x["round_score"], reverse=True):
        c = PLAYER_COLORS[p["id"] % len(PLAYER_COLORS)]
        bust_tag = f" {BRED}[BUST]{RESET}" if p["bust"] else ""
        passed_tag = f" {DIM}[Passé]{RESET}" if p["passed"] and not p["bust"] else ""
        is_winner = "🏆 " if p in winners else "   "
        print(f"  {is_winner}{c}{BOLD}{p['name']:<12}{RESET}{bust_tag}{passed_tag}")
        render_hand(p["hand"])
        print(f"  {'Score manche :':>15} {BYELLOW}{BOLD}{p['round_score']} pts{RESET}  "
              f"Total cumulé : {BGREEN}{BOLD}{p['total_score']} pts{RESET}\n")

    if len(winners) == 1:
        wc = PLAYER_COLORS[winners[0]["id"] % len(PLAYER_COLORS)]
        print(f"  {wc}{BOLD}🎉 {winners[0]['name']} remporte la manche avec {max_score} pts !{RESET}\n")
    else:
        names = ", ".join(w["name"] for w in winners)
        print(f"  {BYELLOW}{BOLD}🤝 Égalité ! {names} remportent la manche avec {max_score} pts !{RESET}\n")

    print_separator("═")

# ── Main ──────────────────────────────────────────────────────────────────────

def setup_players() -> list[dict]:
    """Ask for number of players and their names."""
    print(f"\n  {BOLD}Combien de joueurs ? (2–6){RESET} ", end="")
    while True:
        try:
            n = int(input().strip())
            if 2 <= n <= 6:
                break
            print(f"  {RED}Entrez un nombre entre 2 et 6 :{RESET} ", end="")
        except (ValueError, EOFError):
            print(f"  {RED}Nombre invalide. Réessayez :{RESET} ", end="")

    players = []
    for i in range(n):
        c = PLAYER_COLORS[i % len(PLAYER_COLORS)]
        print(f"  {c}Nom du joueur {i + 1} :{RESET} ", end="")
        try:
            name = input().strip() or f"Joueur {i + 1}"
        except EOFError:
            name = f"Joueur {i + 1}"
        players.append({
            "id": i,
            "name": name,
            "hand": [],
            "round_score": 0,
            "total_score": 0,
            "passed": False,
            "bust": False,
        })
    return players

def print_rules():
    print(f"""
{BOLD}  📖 Règles du jeu :{RESET}

  • Le paquet contient {BOLD}55 cartes{RESET} : carte N = N points, N exemplaires.
    {DIM}(1×[1], 2×[2], ..., 10×[10]){RESET}

  • À votre tour, choisissez :
      {BBLUE}[1]{RESET} Piocher {BOLD}1 carte{RESET}
           → Si doublon avec votre main : {BRED}BUST{RESET} ! Vous perdez toutes vos cartes.
      {BMAGENTA}[3]{RESET} Piocher {BOLD}3 cartes{RESET}
           → {BOLD}1 doublon{RESET} : la carte en doublon est {BYELLOW}défaussée{RESET}, les autres sont gardées.
           → {BOLD}2+ doublons{RESET} : {BRED}BUST{RESET} ! Vous perdez toutes vos cartes.
      {BGREEN}[P]{RESET} {BOLD}Passer{RESET} — vous conservez votre main actuelle.

  • La manche se termine quand tous les joueurs ont passé (ou le paquet est vide).
  • {BOLD}Le joueur avec le plus de points{RESET} remporte la manche.
  • Les scores se cumulent sur plusieurs manches.
""")

def main():
    # Enable ANSI on Windows
    if os.name == "nt":
        os.system("color")
        # Also try via ctypes
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except Exception:
            pass

    clear()
    print_header()
    print_rules()
    print_separator()

    players = setup_players()

    round_num = 1
    while True:
        play_round(players, round_num)

        print(f"  {BOLD}Voulez-vous jouer une autre manche ? {BGREEN}[O]{RESET}{BOLD}/{BRED}[N]{RESET} ", end="")
        try:
            ans = input().strip().lower()
        except EOFError:
            ans = "n"

        if ans in ("o", "oui", "y", "yes"):
            round_num += 1
        else:
            break

    # ── Final scores ──────────────────────────────────────────────────────────
    clear()
    print_header()
    print_separator("═")
    print(f"  {BOLD}{BYELLOW}🏆  Scores Finaux — {round_num} manche(s) jouée(s){RESET}")
    print_separator("═")

    sorted_final = sorted(players, key=lambda p: p["total_score"], reverse=True)
    medals = ["🥇", "🥈", "🥉"]

    for i, p in enumerate(sorted_final):
        c = PLAYER_COLORS[p["id"] % len(PLAYER_COLORS)]
        medal = medals[i] if i < 3 else "  "
        bar_len = int(p["total_score"] / max(1, sorted_final[0]["total_score"]) * 20)
        bar = f"{c}{'█' * bar_len}{RESET}{DIM}{'░' * (20 - bar_len)}{RESET}"
        print(f"  {medal} {c}{BOLD}{p['name']:<12}{RESET} [{bar}] {BYELLOW}{BOLD}{p['total_score']} pts{RESET}")

    print()
    champion = sorted_final[0]
    cc = PLAYER_COLORS[champion["id"] % len(PLAYER_COLORS)]
    print(f"  {cc}{BOLD}🎉 Grand Vainqueur : {champion['name']} avec {champion['total_score']} points !{RESET}")
    print_separator("═")
    print(f"\n  {DIM}Merci d'avoir joué à DRAW !{RESET}\n")

if __name__ == "__main__":
    main()
