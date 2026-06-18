"""Main game class for Sawayama Solitaire."""

import random
import arcade
import os
from typing import List, Tuple, Dict, Optional, Union, Any

from resources.code.card import Card
from resources.code.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_TITLE,
    CARD_SCALE,
    CARD_WIDTH,
    MAT_WIDTH,
    MAT_HEIGHT,
    VERTICAL_MARGIN_PERCENT,
    TOP_Y,
    START_X,
    TABLEAU_Y,
    TABLEAU_OFFSET_X,
    TABLEAU_OFFSET_Y,
    STOCK_WASTE_SPACING,
    X_SPACING,
    CARD_VERTICAL_OFFSET,
    CARD_SUITS,
    CARD_VALUES,
    PILE_COUNT,
    STOCK_PILE,
    WASTE_PILE,
    FOUNDATION_PILE_1,
    FOUNDATION_PILE_4,
    TABLEAU_PILE_1,
    TABLEAU_PILE_7,
    BG_COLOR,
    MAT_COLOR,
    ANIMATION_EASING_THRESHOLD,
)
from resources.code.rules import (
    is_valid_tableau_sequence,
    can_place_on_tableau,
    can_place_on_foundation,
    is_card_in_foundation,
    can_place_on_stock_as_free_cell,
    has_available_tableau_candidate_for,
)
from resources.code.saves import SaveManager


class Game(arcade.Window):
    """Main application class."""

    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)

        # Debug mode (set via environment variable)
        self.debug_mode: bool = os.environ.get("DEBUG_MODE", "").lower() == "true"
        self.is_animating = False
        # Sprite list with all the cards
        self.card_list: arcade.SpriteList[Card] = arcade.SpriteList()

        self.background_color = BG_COLOR

        # List of cards we are dragging with the mouse
        self.held_cards: List[Card] = []

        # Original location of cards we are dragging
        self.held_cards_original_position: List[Tuple[float, float]] = []

        # Sprite list with all the mats
        self.pile_mat_list: arcade.SpriteList[arcade.Sprite] = arcade.SpriteList()

        # Create a list of lists, each holds a pile of cards
        self.piles: List[List[Card]] = []

        # Track if stock has been depleted (no reset allowed)
        self.stock_depleted: bool = False

        # Track the suit for each foundation pile (None until first ace is placed)
        self.foundation_suits: List[Optional[str]] = [None, None, None, None]

        # Background music
        self.background_music: Optional[arcade.Sound] = None

        # Card animation
        self.animated_cards: Dict[Card, Dict[str, Any]] = {}

        # Job queue for auto-move operations
        self.move_queue: List[Tuple[Union[str, int], int]] = []

        # Save manager for persistent wins.
        # Prefer a centralized resources directory (resources/data/saves.json)
        # but fall back to a top-level saves.json for compatibility.
        project_dir = os.path.dirname(__file__)
        resources_root = os.path.join(project_dir, "resources")
        saves_candidate = os.path.join(resources_root, "data", "saves.json")
        if os.path.exists(saves_candidate):
            save_file = saves_candidate
        else:
            save_file = os.path.join(project_dir, "saves.json")
        self.save_manager = SaveManager(save_file)

        # Whether current game has been counted as a win (prevents double-counting)
        self.game_won: bool = False

        # Defer auto-moves until window is visible (first draw cycle)
        self.first_draw_done: bool = False

        # Controls help text (static)
        # Show controls in the window titlebar instead of on-screen overlay.
        controls_short = "Drag cards to move. R = Restart."
        if self.debug_mode:
            controls_short += " D = Debug"
        # Prefer the window instance method `set_caption` (it's part of the
        # arcade Window class). Use getattr to avoid static analysis errors.
        instance_caption = getattr(self, "set_caption", None)
        if callable(instance_caption):
            instance_caption(f"{SCREEN_TITLE} — {controls_short}")
        else:
            # Fallback to module-level API if some arcade versions expose it
            caption_fn = getattr(arcade, "set_caption", None)
            if callable(caption_fn):
                caption_fn(f"{SCREEN_TITLE} — {controls_short}")

        # Load and play music once at startup
        try:
            # Prefer resources/sound/music.ogg if present, else fall back to
            # a top-level music.ogg for backward compatibility.
            project_dir = os.path.dirname(__file__)
            resources_music = os.path.join(project_dir, "resources", "sound", "music.ogg")
            fallback_music = os.path.join(project_dir, "music.ogg")
            music_path = resources_music if os.path.exists(resources_music) else fallback_music
            if os.path.exists(music_path):
                self.background_music = arcade.load_sound(music_path)
                arcade.play_sound(self.background_music, volume=0.3, loop=True)
        except Exception as e:
            print(f"Could not load music: {e}")



    def setup(self):
        """Set up the game here. Call this function to restart the game."""

        # List of cards we are dragging with the mouse
        self.held_cards = []

        # Original location of cards we are dragging
        self.held_cards_original_position = []

        # Reset stock depletion flag
        self.stock_depleted = False

        # Reset foundation suits
        self.foundation_suits = [None, None, None, None]

        # Reset move queue
        self.move_queue = []

        # Reset win flag (do not reset wins_count)
        self.game_won = False

        # Load wins from disk
        self.save_manager.load_wins()

        # Sprite list with all the mats
        self.pile_mat_list = arcade.SpriteList()

        # Create mats in order matching pile indices
        # STOCK_PILE (0) - shifted right by 1.5
        pile = arcade.SpriteSolidColor(int(MAT_WIDTH), int(MAT_HEIGHT), 0, 0, MAT_COLOR)
        pile.position = START_X + TABLEAU_OFFSET_X, TOP_Y
        self.pile_mat_list.append(pile)

        # WASTE_PILE (1) - invisible (background color)
        pile = arcade.SpriteSolidColor(int(MAT_WIDTH), int(MAT_HEIGHT), 0, 0, BG_COLOR)
        pile.position = START_X + TABLEAU_OFFSET_X + STOCK_WASTE_SPACING, TOP_Y
        self.pile_mat_list.append(pile)

        # FOUNDATION_PILE_1-4 (2-5) - vertical stack on left
        foundation_x = START_X
        foundation_y_start = TOP_Y
        for i in range(4):
            pile = arcade.SpriteSolidColor(
                int(MAT_WIDTH), int(MAT_HEIGHT), 0, 0, MAT_COLOR
            )
            pile.position = foundation_x, foundation_y_start - i * (
                MAT_HEIGHT + MAT_HEIGHT * VERTICAL_MARGIN_PERCENT
            )
            self.pile_mat_list.append(pile)

        # TABLEAU_PILE_1-7 (6-12) - shifted right and up
        for i in range(7):
            pile = arcade.SpriteSolidColor(
                int(MAT_WIDTH), int(MAT_HEIGHT), 0, 0, MAT_COLOR
            )
            pile.position = (
                START_X + TABLEAU_OFFSET_X + i * X_SPACING,
                TABLEAU_Y + TABLEAU_OFFSET_Y,
            )
            self.pile_mat_list.append(pile)

        # Create and shuffle cards
        self.card_list = arcade.SpriteList()

        # Create every card (positioned at stock pile location)
        stock_mat = self.pile_mat_list[STOCK_PILE]
        for card_suit in CARD_SUITS:
            for card_value in CARD_VALUES:
                card = Card(card_suit, card_value, CARD_SCALE)
                card.position = stock_mat.position
                self.card_list.append(card)

        # Shuffle the cards
        for pos1 in range(len(self.card_list)):
            pos2 = random.randrange(len(self.card_list))
            self.card_list.swap(pos1, pos2)

        # Create piles
        self.piles = [[] for _ in range(PILE_COUNT)]

        # Put all cards in stock pile
        for card in self.card_list:
            self.piles[STOCK_PILE].append(card)

                # Create a queue for the deal animation
        self.deal_queue = []
        for pile_no in range(TABLEAU_PILE_1, TABLEAU_PILE_7 + 1):
            for _ in range(pile_no - TABLEAU_PILE_1 + 1):
                card = self.piles[STOCK_PILE].pop()
                self.deal_queue.append((card, pile_no))

        # Start the dealing timer
        arcade.schedule(self.deal_next_card, 0.08)


        # Flip up ALL cards in tableau (Sawayama rule: all cards visible)
        for i in range(TABLEAU_PILE_1, TABLEAU_PILE_7 + 1):
            for card in self.piles[i]:
                card.face_up()


    def deal_next_card(self, dt):
        if not self.deal_queue:
            arcade.unschedule(self.deal_next_card)
            self.auto_move_to_foundation()
            return

        card, pile_no = self.deal_queue.pop(0)
        self.piles[pile_no].append(card)
        self.pull_to_top(card)
        card.face_up()

        # Calculate tableau target
        mat = self.pile_mat_list[pile_no]
        i = len(self.piles[pile_no]) - 1
        target_pos = (mat.center_x, mat.center_y - (i * CARD_VERTICAL_OFFSET))

        self.animate_card_to(card, target_pos, duration=0.2)

    def easing_function(self, t: float) -> float:
        """Easing function for smooth animation (ease-in-out cubic)"""
        if t < ANIMATION_EASING_THRESHOLD:
            return 4 * t * t * t
        else:
            return 1 - pow(-2 * t + 2, 3) / 2

    def animate_card_to(
        self, card: Card, target_pos: Tuple[float, float], duration: float = 0.2
    ) -> None:
        """Start animating a card to target position"""
        self.animated_cards[card] = {
            "target": target_pos,
            "start": card.position,
            "duration": duration,
            "elapsed": 0,
        }

    def on_update(self, delta_time: float) -> None:
        """Update animations"""
        cards_to_remove: List[Card] = []
        for card, anim in self.animated_cards.items():
            anim["elapsed"] += delta_time
            if anim["elapsed"] >= anim["duration"]:
                # Animation complete
                card.position = anim["target"]
                cards_to_remove.append(card)
            else:
                # Animate
                t = anim["elapsed"] / anim["duration"]
                ease_t = self.easing_function(t)
                start_x, start_y = anim["start"]
                target_x, target_y = anim["target"]
                card.position = (
                    start_x + (target_x - start_x) * ease_t,
                    start_y + (target_y - start_y) * ease_t,
                )

        for card in cards_to_remove:
            del self.animated_cards[card]

        # Process move queue every frame if no animations running
        if not self.animated_cards:
            if not self.move_queue:
                self.queue_auto_moves()
            if self.move_queue:
                self.process_move_queue()



    def on_draw(self) -> None:
        """Render the screen."""
        # Clear the screen
        self.clear()

        # Draw the mats
        self.pile_mat_list.draw(pixelated=True)

        # Draw the cards
        self.card_list.draw(pixelated=True)

        # Controls are shown in the window titlebar now; no on-screen overlay.

        # Draw wins count in the top-right
        if self.save_manager.wins_text:
            self.save_manager.wins_text.draw()

        # Trigger auto-moves on first draw (after window is visible)
        if not self.first_draw_done:
            self.first_draw_done = True
            self.auto_move_to_foundation()

    def pull_to_top(self, card: Card) -> None:
        """Pull card to top of rendering order"""
        if card in self.card_list:
            self.card_list.remove(card)
            self.card_list.append(card)

    def on_key_press(self, symbol: int, modifiers: int) -> None:
        """User presses key"""
        if symbol == arcade.key.R:
            # Restart
            self.setup()
        elif symbol == arcade.key.D and self.debug_mode:
            # Debug key (debug mode only)
            self.print_debug_info()
        elif symbol == arcade.key.W and self.debug_mode:
            # Win state: instantly solvable debug state (debug mode only)
            self.setup_debug_win_state()

    def setup_debug_win_state(self) -> None:
        """Set up a nearly-won debug state for quick testing.

        Populates foundations with most cards (A-Q of each suit), leaves a few
        Kings in tableau piles so game is instantly solvable.
        """
        # Clear old state
        self.card_list = arcade.SpriteList()
        self.piles = [[] for _ in range(PILE_COUNT)]
        self.foundation_suits = [None, None, None, None]
        self.stock_depleted = True
        self.game_won = False
        self.move_queue = []
        self.animated_cards = {}

        # Add A-Q of each suit to foundations
        for suit_idx, suit in enumerate(CARD_SUITS):
            foundation_idx = FOUNDATION_PILE_1 + suit_idx
            self.foundation_suits[suit_idx] = suit

            for value in CARD_VALUES[:-1]:  # Exclude 'K'
                card = Card(suit, value, CARD_SCALE)
                card.position = self.pile_mat_list[foundation_idx].position
                card.face_up()
                self.piles[foundation_idx].append(card)
                self.card_list.append(card)

        # Add the 4 Kings to tableau (one per pile)
        for suit_idx, suit in enumerate(CARD_SUITS):
            king = Card(suit, "K", CARD_SCALE)
            tableau_idx = TABLEAU_PILE_1 + suit_idx
            king.position = self.pile_mat_list[tableau_idx].position
            king.face_up()
            self.piles[tableau_idx].append(king)
            self.card_list.append(king)

        print("Debug win state loaded. Only 4 Kings remain. Auto-move will trigger next draw.")

    def print_debug_info(self) -> None:
        """Print helpful debug information to the terminal.

        Includes pile counts, top cards for each pile, foundation suits,
        stock_depleted flag, move queue length and animated cards count.
        """
        def pile_label(idx: int) -> str:
            if idx == STOCK_PILE:
                return "STOCK"
            if idx == WASTE_PILE:
                return "WASTE"
            if FOUNDATION_PILE_1 <= idx <= FOUNDATION_PILE_4:
                return f"FOUNDATION{idx - FOUNDATION_PILE_1 + 1}"
            if TABLEAU_PILE_1 <= idx <= TABLEAU_PILE_7:
                return f"TABLEAU{idx - TABLEAU_PILE_1 + 1}"
            return f"PILE{idx}"

        print("--- GAME DEBUG INFO ---")
        print(f"Total piles: {len(self.piles)} (expected {PILE_COUNT})")
        for i, pile in enumerate(self.piles):
            label = pile_label(i)
            count = len(pile)
            top = None
            if count > 0:
                top_card = pile[-1]
                top = f"{top_card.value} of {top_card.suit}"
            print(f"[{i}] {label}: count={count}, top={top}")

        print(f"foundation_suits: {self.foundation_suits}")
        print(f"stock_depleted: {self.stock_depleted}")
        print(f"move_queue (len={len(self.move_queue)}): {self.move_queue}")
        print(f"animated_cards (len={len(self.animated_cards)}): {list(self.animated_cards.keys())}")
        wins = getattr(self.save_manager, "wins_count", None)
        print(f"wins_count: {wins}")
        print("--- END DEBUG ---")

    def get_pile_for_card(self, card: Card) -> Optional[int]:
        """What pile is this card in?"""
        for index, pile in enumerate(self.piles):
            if card in pile:
                return index
        return None

    def remove_card_from_pile(self, card: Card) -> None:
        """Remove card from whatever pile it was in"""
        for pile in self.piles:
            if card in pile:
                pile.remove(card)
                break

    def move_card_to_new_pile(self, card: Card, pile_index: int) -> None:
        """Move the card to a new pile"""
        self.remove_card_from_pile(card)
        self.piles[pile_index].append(card)
        # Ensure the moved card is rendered on top so it is visible
        self.pull_to_top(card)
        self.arrange_cards_in_pile(pile_index)

    def arrange_cards_in_pile(self, pile_index: int) -> None:
        """Fan out cards in a tableau pile so they're all visible"""
        pile: List[Card] = self.piles[pile_index]
        mat: arcade.Sprite = self.pile_mat_list[pile_index]

        # Tableau piles: fan cards vertically
        if TABLEAU_PILE_1 <= pile_index <= TABLEAU_PILE_7:
            for i, card in enumerate(pile):
                card.position = (mat.center_x, mat.center_y - CARD_VERTICAL_OFFSET * i)
        # Foundation piles: no fanning, just stack at mat position
        elif FOUNDATION_PILE_1 <= pile_index <= FOUNDATION_PILE_4:
            if pile:
                pile[-1].position = mat.position
        # Waste pile: fan all cards horizontally to the right
        elif pile_index == WASTE_PILE:
            # Show all cards with horizontal offset (to the right)
            for i, card in enumerate(pile):
                offset = i * (CARD_WIDTH * 0.3)
                card.position = (mat.center_x + offset, mat.center_y)
        # Stock/free cell: just position at mat
        else:
            if pile:
                pile[-1].position = mat.position

    def queue_auto_moves(self) -> None:
        """Queue all possible auto-moves to foundation"""
        # Don't queue if animations are in progress
        if self.animated_cards:
            return

        # Check waste pile — only the topmost (last) card from the 3-card draw
        # can be auto-moved. Do NOT consider earlier cards in the waste stack.
        if len(self.piles[WASTE_PILE]) > 0:
            card = self.piles[WASTE_PILE][-1]
            for foundation_idx in range(FOUNDATION_PILE_1, FOUNDATION_PILE_4 + 1):
                # Before auto-moving from waste, ensure the card is not still useful
                # for stacking in the tableau (Sawayama rule).
                if has_available_tableau_candidate_for(card, self.piles, self.stock_depleted):
                    # Skip auto-moving this card because it could be used in tableau
                    continue

                if len(self.piles[foundation_idx]) == 0 and card.value == "A":
                    if can_place_on_foundation(
                        card, self.piles, foundation_idx, self.foundation_suits
                    ):
                        self.move_queue.append(("waste", foundation_idx))
                        return
                elif len(self.piles[foundation_idx]) > 0:
                    if can_place_on_foundation(
                        card, self.piles, foundation_idx, self.foundation_suits
                    ):
                        self.move_queue.append(("waste", foundation_idx))
                        return

        # Check tableau piles
        for tableau_idx in range(TABLEAU_PILE_1, TABLEAU_PILE_7 + 1):
            if len(self.piles[tableau_idx]) > 0:
                card = self.piles[tableau_idx][-1]
                # Only auto-move this tableau top card if it cannot be used to stack
                # a lower-ranked opposite-color card in any tableau.
                if has_available_tableau_candidate_for(card, self.piles, self.stock_depleted):
                    continue

                for foundation_idx in range(FOUNDATION_PILE_1, FOUNDATION_PILE_4 + 1):
                    if can_place_on_foundation(
                        card, self.piles, foundation_idx, self.foundation_suits
                    ):
                        self.move_queue.append((tableau_idx, foundation_idx))
                        return

        # Check free cell (stock pile when empty)
        if len(self.piles[STOCK_PILE]) > 0 and self.stock_depleted:
            card = self.piles[STOCK_PILE][0]
            # Respect the same "don't auto-move if still useful for tableau" rule
            if not has_available_tableau_candidate_for(card, self.piles, self.stock_depleted):
                for foundation_idx in range(FOUNDATION_PILE_1, FOUNDATION_PILE_4 + 1):
                    if can_place_on_foundation(
                        card, self.piles, foundation_idx, self.foundation_suits
                    ):
                        self.move_queue.append(("stock", foundation_idx))
                        return

    def process_move_queue(self) -> None:
        """Process one move from the queue"""
        if not self.move_queue or self.animated_cards:
            return

        source_pile_id, target_idx = self.move_queue.pop(0)

        # Determine source pile
        if source_pile_id == "waste":
            source_idx = WASTE_PILE
        elif source_pile_id == "stock":
            source_idx = STOCK_PILE
        else:
            source_idx = source_pile_id

        # Ensure static analyzer knows this is an int from here on.
        assert isinstance(source_idx, int), "source_idx must be an int"

        source_pile = self.piles[source_idx]
        if not source_pile:
            return

        card = source_pile[-1]

        # Move card
        source_pile.pop()
        self.piles[target_idx].append(card)

        # Ensure the moved card is rendered on top so foundation top is visible
        self.pull_to_top(card)

        # Update foundation suits if needed
        suit_index = target_idx - FOUNDATION_PILE_1
        if len(self.piles[target_idx]) == 1:
            self.foundation_suits[suit_index] = card.suit

        # Animate and rearrange
        target_pos = self.pile_mat_list[target_idx].position
        self.animate_card_to(card, target_pos, duration=0.3)

        if TABLEAU_PILE_1 <= source_idx <= TABLEAU_PILE_7:
            self.arrange_cards_in_pile(source_idx)

        # Queue next move after this one completes
        self.queue_auto_moves()
        # After moving a card, check if we've completed the game
        self.check_for_win()

    def auto_move_to_foundation(self) -> None:
        """Entry point for auto-moves - queue and process"""
        self.queue_auto_moves()
        self.process_move_queue()

    def check_for_win(self) -> None:
        """Check if the game is won (all cards on foundations). If so, record a win."""
        if self.game_won:
            return

        total_on_foundations = sum(
            len(self.piles[i]) for i in range(FOUNDATION_PILE_1, FOUNDATION_PILE_4 + 1)
        )
        if total_on_foundations == 52:
            # Record the win
            self.save_manager.increment_wins()
            self.game_won = True
            print(f"Game won! Total wins: {self.save_manager.wins_count}")

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int) -> None:
        """Called when the user presses a mouse button."""
        if self.animated_cards:
            return
        # Get list of cards we've clicked on
        cards = arcade.get_sprites_at_point((x, y), self.card_list)

        # Have we clicked on a card?
        if len(cards) > 0:
            # Might be a stack of cards, get the top one
            primary_card = cards[-1]
            assert isinstance(primary_card, Card)

            # Figure out what pile the card is in
            pile_index = self.get_pile_for_card(primary_card)

            # If we couldn't determine the pile (shouldn't normally happen), bail.
            if pile_index is None:
                return

            # Are we clicking on the stock pile to flip cards?
            if pile_index == STOCK_PILE and not self.stock_depleted:
                if len(self.piles[STOCK_PILE]) > 0:
                    # 1. Block further input by ensuring we don't process more clicks
                    # while these animations are added to the dictionary.

                    cards_to_flip = min(3, len(self.piles[STOCK_PILE]))

                    # Calculate where the NEXT card in the waste pile should start its X offset
                    # We look at the count BEFORE we add new ones for the base offset
                    current_waste_count = len(self.piles[WASTE_PILE])

                    for i in range(cards_to_flip):
                        card = self.piles[STOCK_PILE].pop()
                        self.piles[WASTE_PILE].append(card)
                        self.pull_to_top(card)
                        card.face_up()

                        # 2. FIX: Calculate target_x using the index within the waste pile
                        # 'i' represents the 0th, 1st, or 2nd card being moved in this specific draw
                        waste_mat = self.pile_mat_list[WASTE_PILE]
                        horizontal_offset = (current_waste_count + i) * (CARD_WIDTH * 0.3)

                        target_x = waste_mat.center_x + horizontal_offset
                        target_y = waste_mat.center_y

                        # 3. Trigger flight
                        self.animate_card_to(card, (target_x, target_y), duration=0.3)

                    if len(self.piles[STOCK_PILE]) == 0:
                        self.stock_depleted = True


                    # 4. Handle Sawayama-specific stock depletion
                    if len(self.piles[STOCK_PILE]) == 0:
                        self.stock_depleted = True

                    # 5. Check for auto-moves once they land
                    self.auto_move_to_foundation()

            elif primary_card.is_face_down:
                # Is the card face down? In tableau? Then flip up
                primary_card.face_up()
            elif is_card_in_foundation(primary_card, self.piles):
                # Cards in foundation cannot be picked up
                pass
            else:
                # Figure out what pile the card is in and its position
                card_index = self.piles[pile_index].index(primary_card)

                # Waste pile: only top card can be moved
                if pile_index == WASTE_PILE:
                    if card_index == len(self.piles[pile_index]) - 1:
                        # This is the top card of waste pile
                        self.held_cards = [primary_card]
                        self.held_cards_original_position = [primary_card.position]
                        self.pull_to_top(primary_card)
                # Tableau piles: validate sequences if dragging multiple cards
                elif TABLEAU_PILE_1 <= pile_index <= TABLEAU_PILE_7:
                    # Check if there are cards below this one
                    if card_index + 1 < len(self.piles[pile_index]):
                        # There are cards below; must form a valid sequence to pick up
                        candidate_cards = [primary_card]
                        for i in range(card_index + 1, len(self.piles[pile_index])):
                            candidate_cards.append(self.piles[pile_index][i])

                        # Only grab if it forms a valid sequence
                        if is_valid_tableau_sequence(candidate_cards):
                            self.held_cards = [primary_card]
                            self.held_cards_original_position = [primary_card.position]
                            self.pull_to_top(primary_card)
                            for card in candidate_cards[1:]:
                                self.held_cards.append(card)
                                self.held_cards_original_position.append(card.position)
                                self.pull_to_top(card)
                    else:
                        # Top card of tableau: can always be picked up
                        self.held_cards = [primary_card]
                        self.held_cards_original_position = [primary_card.position]
                        self.pull_to_top(primary_card)

    def on_mouse_release(self, x: float, y: float, button: int, modifiers: int):
        """Called when the user releases a mouse button."""
        if self.animated_cards:
            return
        # If we don't have any cards, who cares
        if len(self.held_cards) == 0:
            return

        # Find the closest pile (may be None)
        closest = arcade.get_closest_sprite(self.held_cards[0], self.pile_mat_list)
        reset_position = True

        # If we found a pile, see if we are in contact with it
        if closest is not None:
            pile, _ = closest
            if arcade.check_for_collision(self.held_cards[0], pile):
                # What pile is it?
                pile_index = self.pile_mat_list.index(pile)

                # Is it the same pile we came from?
                source_pile_for_held = self.get_pile_for_card(self.held_cards[0])
                if source_pile_for_held is not None and pile_index == source_pile_for_held:
                    # If so, who cares. We'll just reset our position.
                    pass

                # Prevent moving cards FROM foundation back to anywhere
                elif is_card_in_foundation(self.held_cards[0], self.piles):
                    # Cards in foundation cannot be moved
                    pass

                # Is it a tableau pile?
                elif TABLEAU_PILE_1 <= pile_index <= TABLEAU_PILE_7:
                    # Check if move is valid
                    if can_place_on_tableau(self.held_cards[0], self.piles, pile_index):
                        # Check if sequence is valid (if multiple cards)
                        if len(self.held_cards) > 1:
                            if not is_valid_tableau_sequence(self.held_cards):
                                # Invalid sequence, don't move
                                pass
                            else:
                                # Valid sequence, place cards
                                source_pile = self.get_pile_for_card(self.held_cards[0])
                                for card in self.held_cards:
                                    self.remove_card_from_pile(card)
                                    self.piles[pile_index].append(card)
                                self.arrange_cards_in_pile(pile_index)
                                if source_pile is not None:
                                    self.arrange_cards_in_pile(source_pile)
                                reset_position = False
                        else:
                            # Single card move is always valid if can_place_on_tableau passed
                            source_pile = self.get_pile_for_card(self.held_cards[0])
                            for card in self.held_cards:
                                self.remove_card_from_pile(card)
                                self.piles[pile_index].append(card)
                            self.arrange_cards_in_pile(pile_index)
                            if source_pile is not None:
                                self.arrange_cards_in_pile(source_pile)
                            reset_position = False

                # Is it a foundation pile and only one card held?
                elif (
                    FOUNDATION_PILE_1 <= pile_index <= FOUNDATION_PILE_4
                    and len(self.held_cards) == 1
                ):
                    # Check if move is valid
                    if can_place_on_foundation(
                        self.held_cards[0], self.piles, pile_index, self.foundation_suits
                    ):
                        # Move position of card to pile
                        self.held_cards[0].position = pile.position
                        # Move card to new pile
                        source_pile = self.get_pile_for_card(self.held_cards[0])
                        suit_index = pile_index - FOUNDATION_PILE_1

                        # If this is the first card (ace), set the foundation's suit
                        if len(self.piles[pile_index]) == 0:
                            self.foundation_suits[suit_index] = self.held_cards[0].suit

                        for card in self.held_cards:
                            self.remove_card_from_pile(card)
                            self.piles[pile_index].append(card)
                        if source_pile is not None:
                            self.arrange_cards_in_pile(source_pile)
                        reset_position = False
                        # After a manual foundation move, check for win
                        self.check_for_win()

                # Is it the stock pile (now a free cell when depleted) and only one card held?
                elif pile_index == STOCK_PILE and len(self.held_cards) == 1:
                    # Check if stock is depleted (can be used as free cell)
                    if can_place_on_stock_as_free_cell(self.piles, self.stock_depleted):
                        # Move card to new pile
                        for card in self.held_cards:
                            self.remove_card_from_pile(card)
                            self.piles[STOCK_PILE].append(card)
                            card.position = pile.position
                        reset_position = False

        if reset_position:
            # Reset each card's position to its original spot
            for pile_index, card in enumerate(self.held_cards):
                card.position = self.held_cards_original_position[pile_index]

        # We are no longer holding cards
        self.held_cards = []

        # Auto-move cards to foundation if possible
        self.auto_move_to_foundation()

    def on_mouse_drag(self, x: float, y: float, dx: float, dy: float, buttons, modifiers) -> None:
        """User moves mouse"""
        if self.animated_cards:
            return
        # If we are holding cards, move them with the mouse
        for card in self.held_cards:
            card.center_x += dx
            card.center_y += dy
