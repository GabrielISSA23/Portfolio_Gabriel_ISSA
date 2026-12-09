# Creation of a Minimax algorithm capable of playing Super Tic-Tac-Toe (C Project) 

## Principle of the project 

The first programming language I learned was C in 2023, when I arrived at Centrale Lille. As part of the "Advanced Algorithms and Programming" course, we worked on a project that involved creating a minimax algorithm capable of playing Ultimate Tic-Tac-Toe.

## Ultimate Tic Tac Toe rules 

Super Tic-Tac-Toe is an advanced version of the classic Tic-Tac-Toe game, played on a 3×3 grid of smaller Tic-Tac-Toe boards. Each move determines which small board the opponent must play in next, making the game more strategic and challenging. (more infos on https://en.wikipedia.org/wiki/Ultimate_tic-tac-toe) 

## Program Structure

The project is mainly organized into two parts:

- `bot_super_morpion/` contains the bot implementation, Super Tic-Tac-Toe-specific functions, and graphical generation files.
- `fonctions_aux/` contains general-purpose functions used to represent a game state, build a decision tree, and implement the Minimax algorithm.

The main directory structure is as follows:

```text
MinMax_SuperTicTacToe/
├── README.md
├── bot_super_morpion/
│   ├── main.c
│   ├── makefile
│   ├── sm-bot.exe
│   ├── morpion_to_S.c/.h
│   ├── posGraphUltimate.c/.h
│   ├── gestionGraphUltimate.c/.h
│   └── morpionUlt.dot
└── fonctions_aux/
    ├── morpion.c/.h
    ├── posGraph.c/.h
    ├── minimax.c/.h
    └── gestionGraph.c/.h
```

### Main Bot Functions

#### `main.c`

The entry point of the program. It:

1. Checks that the bot receives the two expected arguments:
   - The game position in FEN format.
   - The remaining time.
2. Extracts the FEN position and the last move played.
3. Converts this position into a `posGraphUltimate` structure.
4. Calls `LaunchBot()` to calculate the best move.
5. Prints the selected move in the format `<board><square>`, for example `45` for board 4 and square 5.

Compilation produces the `sm-bot.exe` executable.

#### `morpion_to_S.c`

Contains the main move-selection logic.

- `LaunchBot()` selects the board and square to play.
- `evaluation()` explores possible moves up to a limited search depth called `horizon`.
- If the previous move forces the next move to be played on a specific board, the bot searches directly within that board.
- If the required board has already been won or is full, the bot selects another available board.

#### `posGraphUltimate.c`

Converts the FEN position into a representation that can be processed by the program.

A game consists of ten `posGraph` structures:

- Nine structures represent the individual small boards.
- The tenth represents the overall state of the Super Tic-Tac-Toe board.

These structures allow the bot to determine which squares are available, which small boards have been won, and which player has won each board.

#### `gestionGraphUltimate.c`

Generates a graphical representation of the current position in the `morpionUlt.dot` file. This file uses the Graphviz DOT format and can be converted into an image to visualize the board.

Boards that have already been won are displayed entirely in the winner's color:

- `o` → white
- `x` → black

### Auxiliary Functions

#### `morpion.c`

Handles operations related to a standard Tic-Tac-Toe game:

- Displaying the board.
- Playing a turn.
- Automatically playing a move.
- Converting moves between their textual representation (such as `a1`) and their numerical index.
- Checking whether a position is won or drawn.

The `isNodeTerminal()` function returns:

- `1` when a player has aligned three symbols.
- `2` when no empty squares remain.
- `0` when the game can continue.

#### `posGraph.c`

Handles the compact representation of the board.

A position is stored as a compressed string to reduce the amount of data being processed. The main functions allow the program to:

- Convert a compressed string into a nine-square array.
- Convert an array into a compressed string.
- Generate a new position after a move.
- Display or compare positions.

#### `minimax.c`

Implements a general-purpose Minimax decision tree algorithm.

The recursive `decisionTree()` function:

1. Explores all possible moves.
2. Generates the resulting positions.
3. Switches the current player at each level.
4. Assigns an evaluation score to terminal positions.
5. Selects the best recursively calculated score.

It can also generate a DOT file representing the complete decision tree.

### How the Bot Works

When a game starts, the bot receives a position in FEN format. This string is converted into ten arrays: nine representing the individual boards and one representing the overall board.

After conversion:

1. The last move determines which board the next move must be played on.
2. `LaunchBot()` checks whether that board is still playable.
3. If the board has already been won or is full, the bot can select another available board.
4. `evaluation()` explores possible moves across several search levels.
5. `CoupOpti()` assigns a score to each possible move within a small board.
6. The bot combines the evaluations of the explored moves and selects the move with the highest score.
7. The final move is returned in the format `<board_number><square_number>`.

The bot therefore relies on a combination of:

- Winning-state detection.
- Recursive search.
- Local board evaluation.
- Search limited by a maximum depth called `horizon`.

## Compilation and Usage

From the `bot_super_morpion` directory, run the following command:

```bash
make
```

The program can then be executed using:

```bash
./sm-bot.exe "[FEN_POSITION] [LAST_MOVE]" REMAINING_TIME
```

Example:

```bash
./sm-bot.exe "6xoxOOOX2xo1ox1oXx2xo4oox4ox 14 x" 60
```

The first argument contains the FEN position, the last move played, and the player to move. The second argument represents the bot's remaining time.





