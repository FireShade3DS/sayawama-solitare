"""Game rule validation and helper functions."""

from typing import List, Optional
from resources.code.card import Card
from resources.code.constants import (
    RED_SUITS,
    FOUNDATION_PILE_1,
    FOUNDATION_PILE_4,
    TABLEAU_PILE_1,
    TABLEAU_PILE_7,
    WASTE_PILE,
    STOCK_PILE,
)


def card_is_red(suit: str) -> bool:
    """Check if a card suit is red"""
    return suit in RED_SUITS


def card_rank_value(card: Card) -> int:
    """Convert card rank to numeric value"""
    rank_values = {
        "A": 1,
        "2": 2,
        "3": 3,
        "4": 4,
        "5": 5,
        "6": 6,
        "7": 7,
        "8": 8,
        "9": 9,
        "10": 10,
        "J": 11,
        "Q": 12,
        "K": 13,
    }
    return rank_values[card.value]


def is_valid_tableau_sequence(cards: List[Card]) -> bool:
    """Check if cards form a valid tableau sequence (alternating color, descending rank)"""
    if not cards:
        return False

    for i in range(len(cards) - 1):
        current = cards[i]
        next_card = cards[i + 1]

        # Check if colors alternate
        current_is_red = card_is_red(current.suit)
        next_is_red = card_is_red(next_card.suit)
        if current_is_red == next_is_red:
            return False

        # Check if ranks are descending by 1
        current_rank = card_rank_value(current)
        next_rank = card_rank_value(next_card)
        if current_rank - next_rank != 1:
            return False

    return True


def can_place_on_tableau(
    card: Card, piles: List[List[Card]], target_pile_index: int
) -> bool:
    """Check if card can be placed on tableau pile"""
    if len(piles[target_pile_index]) == 0:
        # Empty pile - any card can go there
        return True

    top_card = piles[target_pile_index][-1]

    # Check color alternation
    card_is_red_bool = card_is_red(card.suit)
    top_is_red = card_is_red(top_card.suit)
    if card_is_red_bool == top_is_red:
        return False

    # Check rank (card must be one less than top card)
    card_rank = card_rank_value(card)
    top_rank = card_rank_value(top_card)
    return card_rank == top_rank - 1


def can_place_on_foundation(
    card: Card,
    piles: List[List[Card]],
    target_pile_index: int,
    foundation_suits: List[Optional[str]],
) -> bool:
    """Check if card can be placed on foundation pile"""
    pile = piles[target_pile_index]
    suit_index = target_pile_index - FOUNDATION_PILE_1

    if len(pile) == 0:
        # Empty foundation - must start with Ace
        # First ace determines the suit for this foundation
        return card.value == "A"

    # Check if card matches foundation's suit
    if foundation_suits[suit_index] != card.suit:
        return False

    # Must be next card in sequence
    top_card = pile[-1]
    top_rank = card_rank_value(top_card)
    card_rank = card_rank_value(card)
    return card_rank == top_rank + 1


def is_card_in_foundation(card: Card, piles: List[List[Card]]) -> bool:
    """Check if card is currently in any foundation pile"""
    for i in range(FOUNDATION_PILE_1, FOUNDATION_PILE_4 + 1):
        if card in piles[i]:
            return True
    return False


def can_place_on_stock_as_free_cell(
    piles: List[List[Card]], stock_depleted: bool
) -> bool:
    """Check if stock can be used as free cell (must be empty, max 1 card)"""
    return stock_depleted and len(piles[STOCK_PILE]) == 0


def has_available_tableau_candidate_for(
    target_card: Card, piles: List[List[Card]], stock_depleted: bool
) -> bool:
    """Return True if there exists an available card that could be stacked onto target_card in a tableau.

    "Available" means the card is currently movable (top of a tableau pile, the top of the waste,
    or the stock acting as a free cell). We only consider face-up, immediately-movable cards. This
    implements the Sawayama auto-move rule: don't auto-play a card to foundation if it could still be
    used to stack another card in the tableau.
    """
    # Can't be stacked onto A
    target_rank = card_rank_value(target_card)
    needed_rank = target_rank - 1
    if needed_rank < 1:
        return False

    target_is_red = target_card.suit in ["Hearts", "Diamonds"]

    # Check waste top (only topmost is movable)
    if len(piles[WASTE_PILE]) > 0:
        waste_card = piles[WASTE_PILE][-1]
        if (
            waste_card.is_face_up
            and card_rank_value(waste_card) == needed_rank
        ):
            if (card_is_red(waste_card.suit)) != target_is_red:
                return True

    # Check tableau tops (only topmost cards are immediately movable)
    for tableau_idx in range(TABLEAU_PILE_1, TABLEAU_PILE_7 + 1):
        if len(piles[tableau_idx]) > 0:
            top = piles[tableau_idx][-1]
            if top.is_face_up and card_rank_value(top) == needed_rank:
                if (card_is_red(top.suit)) != target_is_red:
                    return True

    # Check stock-as-free-cell (one card remaining in stock when stock is depleted)
    if can_place_on_stock_as_free_cell(piles, stock_depleted) and len(piles[STOCK_PILE]) > 0:
        stock_card = piles[STOCK_PILE][0]
        # If it's face up and matches needed rank/color
        if (
            getattr(stock_card, "is_face_up", False)
            and card_rank_value(stock_card) == needed_rank
        ):
            if (card_is_red(stock_card.suit)) != target_is_red:
                return True

    return False
