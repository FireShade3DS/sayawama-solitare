"""Game constants and configuration."""

import arcade

# Screen title and size
SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 768
SCREEN_TITLE = "Sawayama Solitaire"

# Constants for sizing
CARD_SCALE = 0.6

# How big are the cards?
CARD_WIDTH = 140 * CARD_SCALE
CARD_HEIGHT = 190 * CARD_SCALE

# How big is the mat we'll place the card on?
MAT_PERCENT_OVERSIZE = 1.25
MAT_HEIGHT = int(CARD_HEIGHT * MAT_PERCENT_OVERSIZE)
MAT_WIDTH = int(CARD_WIDTH * MAT_PERCENT_OVERSIZE)

# How much space do we leave as a gap between the mats?
VERTICAL_MARGIN_PERCENT = 0.10
HORIZONTAL_MARGIN_PERCENT = 0.10

# The Y of the stock/waste and foundation row (top)
TOP_Y = SCREEN_HEIGHT - MAT_HEIGHT / 2 - MAT_HEIGHT * VERTICAL_MARGIN_PERCENT

# The X of where to start putting things on the left side
START_X = MAT_WIDTH / 2 + MAT_WIDTH * HORIZONTAL_MARGIN_PERCENT

# The Y of the tableau row (bottom) - moved up to show fanned cards
TABLEAU_Y = int(SCREEN_HEIGHT * 0.35)

# Tableau offset (shift right and up)
TABLEAU_OFFSET_X = MAT_WIDTH * 1.5
TABLEAU_OFFSET_Y = int(SCREEN_HEIGHT * 0.15)

# Spacing between stock and waste piles
STOCK_WASTE_SPACING = MAT_WIDTH * 1

# The Y of the middle row (for spacing if needed)
MIDDLE_Y = (TOP_Y + TABLEAU_Y) / 2

# How far apart each pile goes
X_SPACING = MAT_WIDTH + MAT_WIDTH * HORIZONTAL_MARGIN_PERCENT

# Foundation piles start from the right
FOUNDATION_START_X = SCREEN_WIDTH - (4 * X_SPACING) - START_X

# Card constants
CARD_VALUES = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
CARD_SUITS = ["Clubs", "Hearts", "Spades", "Diamonds"]

# If we fan out cards stacked on each other, how far apart to fan them?
CARD_VERTICAL_OFFSET = CARD_HEIGHT * CARD_SCALE * 0.3

# Card back image
# Good contrast against green background (AMAZON):
#   Red cards - strong contrast
#   Blue cards - decent contrast
# Pattern options:
#   1 = Blank
#   2 = Bunch of suits
#   3 = Border
#   4 = Border + bunch of suits
#   5 = Border + 4 suits
FACE_DOWN_IMAGE = ":resources:images/cards/cardBack_red5.png"

# Pile constants
PILE_COUNT = 13
STOCK_PILE = 0
WASTE_PILE = 1
FOUNDATION_PILE_1 = 2
FOUNDATION_PILE_2 = 3
FOUNDATION_PILE_3 = 4
FOUNDATION_PILE_4 = 5
TABLEAU_PILE_1 = 6
TABLEAU_PILE_2 = 7
TABLEAU_PILE_3 = 8
TABLEAU_PILE_4 = 9
TABLEAU_PILE_5 = 10
TABLEAU_PILE_6 = 11
TABLEAU_PILE_7 = 12

# Pile range helpers
FOUNDATION_PILES = range(FOUNDATION_PILE_1, FOUNDATION_PILE_4 + 1)
TABLEAU_PILES = range(TABLEAU_PILE_1, TABLEAU_PILE_7 + 1)

# Card colors
RED_SUITS = {"Hearts", "Diamonds"}
BLACK_SUITS = {"Clubs", "Spades"}

# Board colors
MAT_COLOR = (107, 142, 35, 255)  # OLIVE_DRAB
BG_COLOR = arcade.color.AMAZON

# Animation
ANIMATION_DURATION = 0.3
ANIMATION_EASING_THRESHOLD = 0.5
