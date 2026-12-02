#include "raylib.h"
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

#define BOARD_SIZE 8
#define TILE_SIZE 80
#define BOARD_OFFSET_X 40
#define BOARD_OFFSET_Y 60
#define WINDOW_WIDTH (BOARD_SIZE * TILE_SIZE + 80)
#define WINDOW_HEIGHT (BOARD_SIZE * TILE_SIZE + 120)

typedef enum {
    PIECE_EMPTY = 0,
    PAWN,
    KNIGHT,
    BISHOP,
    ROOK,
    QUEEN,
    KING
} PieceType;

typedef enum {
    PIECE_NONE = 0,
    PIECE_WHITE,
    PIECE_BLACK
} PieceColor;

typedef struct {
    PieceType type;
    PieceColor color;
    bool hasMoved;
} Piece;

typedef struct {
    int fromRow, fromCol;
    int toRow, toCol;
    bool isEnPassant;
    bool isCastleKingSide;
    bool isCastleQueenSide;
    bool isPromotion;
} Move;

typedef enum {
    STATE_PLAYING,
    STATE_CHECKMATE,
    STATE_STALEMATE
} GameState;

Piece board[BOARD_SIZE][BOARD_SIZE];
PieceColor currentTurn = PIECE_WHITE;
GameState gameState = STATE_PLAYING;

int epRow = -1, epCol = -1;

int selectedRow = -1, selectedCol = -1;
Move validMoves[64];
int validMoveCount = 0;

void InitBoard(void);
bool IsInsideBoard(int r, int c);
PieceColor OppositeColor(PieceColor c);
bool IsSquareAttacked(int r, int c, PieceColor byColor, Piece b[8][8]);
bool IsInCheck(PieceColor color, Piece b[8][8]);
void GeneratePseudoMoves(int r, int c, Move moves[], int *count, bool checkCastling);
void GenerateLegalMoves(int r, int c, Move moves[], int *count);
bool HasAnyLegalMoves(PieceColor color);
void ExecuteMove(Move m);
void UpdateGameState(void);
void DrawPieceVector(Piece p, int x, int y);
void DrawBoardAndUI(void);

int main(void) {
    InitWindow(WINDOW_WIDTH, WINDOW_HEIGHT, "C Chess - Castling, En Passant, Stalemate");
    SetTargetFPS(60);

    InitBoard();

    while (!WindowShouldClose()) {
        if (IsKeyPressed(KEY_R)) {
            InitBoard();
        }

        if (gameState == STATE_PLAYING && IsMouseButtonPressed(MOUSE_LEFT_BUTTON)) {
            Vector2 mouse = GetMousePosition();
            int col = (mouse.x - BOARD_OFFSET_X) / TILE_SIZE;
            int row = (mouse.y - BOARD_OFFSET_Y) / TILE_SIZE;

            if (mouse.x >= BOARD_OFFSET_X && mouse.y >= BOARD_OFFSET_Y &&
                IsInsideBoard(row, col)) {
                bool moved = false;
                for (int i = 0; i < validMoveCount; i++) {
                    if (validMoves[i].toRow == row && validMoves[i].toCol == col) {
                        ExecuteMove(validMoves[i]);
                        selectedRow = -1;
                        selectedCol = -1;
                        validMoveCount = 0;
                        moved = true;
                        break;
                    }
                }

                if (!moved) {
                    if (board[row][col].color == currentTurn) {
                        selectedRow = row;
                        selectedCol = col;
                        GenerateLegalMoves(row, col, validMoves, &validMoveCount);
                    } else {
                        selectedRow = -1;
                        selectedCol = -1;
                        validMoveCount = 0;
                    }
                }
            }
        }

        BeginDrawing();
        ClearBackground((Color){30, 30, 35, 255});
        DrawBoardAndUI();
        EndDrawing();
    }

    CloseWindow();
    return 0;
}

void InitBoard(void) {
    memset(board, 0, sizeof(board));
    currentTurn = PIECE_WHITE;
    gameState = STATE_PLAYING;
    epRow = -1;
    epCol = -1;
    selectedRow = -1;
    selectedCol = -1;
    validMoveCount = 0;

    PieceType backRank[8] = {ROOK, KNIGHT, BISHOP, QUEEN, KING, BISHOP, KNIGHT, ROOK};

    for (int c = 0; c < 8; c++) {
        board[0][c] = (Piece){backRank[c], PIECE_BLACK, false};
        board[1][c] = (Piece){PAWN, PIECE_BLACK, false};
        board[6][c] = (Piece){PAWN, PIECE_WHITE, false};
        board[7][c] = (Piece){backRank[c], PIECE_WHITE, false};
    }
}

bool IsInsideBoard(int r, int c) {
    return r >= 0 && r < 8 && c >= 0 && c < 8;
}

PieceColor OppositeColor(PieceColor c) {
    return (c == PIECE_WHITE) ? PIECE_BLACK : PIECE_WHITE;
}

bool IsSquareAttacked(int r, int c, PieceColor byColor, Piece b[8][8]) {
    int pawnDir = (byColor == PIECE_WHITE) ? 1 : -1;
    if (IsInsideBoard(r + pawnDir, c - 1) && b[r + pawnDir][c - 1].color == byColor && b[r + pawnDir][c - 1].type == PAWN) return true;
    if (IsInsideBoard(r + pawnDir, c + 1) && b[r + pawnDir][c + 1].color == byColor && b[r + pawnDir][c + 1].type == PAWN) return true;

    int knDr[8] = {-2, -2, -1, -1, 1, 1, 2, 2};
    int knDc[8] = {-1, 1, -2, 2, -2, 2, -1, 1};
    for (int i = 0; i < 8; i++) {
        int nr = r + knDr[i], nc = c + knDc[i];
        if (IsInsideBoard(nr, nc) && b[nr][nc].color == byColor && b[nr][nc].type == KNIGHT) return true;
    }

    for (int dr = -1; dr <= 1; dr++) {
        for (int dc = -1; dc <= 1; dc++) {
            if (dr == 0 && dc == 0) continue;
            int nr = r + dr, nc = c + dc;
            if (IsInsideBoard(nr, nc) && b[nr][nc].color == byColor && b[nr][nc].type == KING) return true;
        }
    }

    int orthDr[4] = {-1, 1, 0, 0};
    int orthDc[4] = {0, 0, -1, 1};
    for (int i = 0; i < 4; i++) {
        int nr = r + orthDr[i], nc = c + orthDc[i];
        while (IsInsideBoard(nr, nc)) {
            if (b[nr][nc].type != PIECE_EMPTY) {
                if (b[nr][nc].color == byColor && (b[nr][nc].type == ROOK || b[nr][nc].type == QUEEN)) return true;
                break;
            }
            nr += orthDr[i];
            nc += orthDc[i];
        }
    }

    int diagDr[4] = {-1, -1, 1, 1};
    int diagDc[4] = {-1, 1, -1, 1};
    for (int i = 0; i < 4; i++) {
        int nr = r + diagDr[i], nc = c + diagDc[i];
        while (IsInsideBoard(nr, nc)) {
            if (b[nr][nc].type != PIECE_EMPTY) {
                if (b[nr][nc].color == byColor && (b[nr][nc].type == BISHOP || b[nr][nc].type == QUEEN)) return true;
                break;
            }
            nr += diagDr[i];
            nc += diagDc[i];
        }
    }

    return false;
}

bool IsInCheck(PieceColor color, Piece b[8][8]) {
    for (int r = 0; r < 8; r++) {
        for (int c = 0; c < 8; c++) {
            if (b[r][c].color == color && b[r][c].type == KING) {
                return IsSquareAttacked(r, c, OppositeColor(color), b);
            }
        }
    }
    return false;
}

void AddMove(Move moves[], int *count, int fr, int fc, int tr, int tc) {
    if (board[tr][tc].type == KING) return;
    Move m = {fr, fc, tr, tc, false, false, false, false};
    if (board[fr][fc].type == PAWN && (tr == 0 || tr == 7)) {
        m.isPromotion = true;
    }
    moves[(*count)++] = m;
}

void GeneratePseudoMoves(int r, int c, Move moves[], int *count, bool checkCastling) {
    *count = 0;
    Piece p = board[r][c];
    if (p.type == PIECE_EMPTY) return;

    PieceColor opp = OppositeColor(p.color);

    if (p.type == PAWN) {
        int dir = (p.color == PIECE_WHITE) ? -1 : 1;
        int startRow = (p.color == PIECE_WHITE) ? 6 : 1;

        if (IsInsideBoard(r + dir, c) && board[r + dir][c].type == PIECE_EMPTY) {
            AddMove(moves, count, r, c, r + dir, c);
            if (r == startRow && board[r + 2 * dir][c].type == PIECE_EMPTY) {
                AddMove(moves, count, r, c, r + 2 * dir, c);
            }
        }

        int capCols[2] = {c - 1, c + 1};
        for (int i = 0; i < 2; i++) {
            int nc = capCols[i];
            int nr = r + dir;
            if (IsInsideBoard(nr, nc)) {
                if (board[nr][nc].color == opp) {
                    AddMove(moves, count, r, c, nr, nc);
                } else if (nr == epRow && nc == epCol) {
                    Move m = {r, c, nr, nc, true, false, false, false};
                    moves[(*count)++] = m;
                }
            }
        }
    } else if (p.type == KNIGHT) {
        int dr[8] = {-2, -2, -1, -1, 1, 1, 2, 2};
        int dc[8] = {-1, 1, -2, 2, -2, 2, -1, 1};
        for (int i = 0; i < 8; i++) {
            int nr = r + dr[i], nc = c + dc[i];
            if (IsInsideBoard(nr, nc) && board[nr][nc].color != p.color) {
                AddMove(moves, count, r, c, nr, nc);
            }
        }
    } else if (p.type == KING) {
        for (int dr = -1; dr <= 1; dr++) {
            for (int dc = -1; dc <= 1; dc++) {
                if (dr == 0 && dc == 0) continue;
                int nr = r + dr, nc = c + dc;
                if (IsInsideBoard(nr, nc) && board[nr][nc].color != p.color) {
                    AddMove(moves, count, r, c, nr, nc);
                }
            }
        }

        if (checkCastling && !p.hasMoved && !IsInCheck(p.color, board)) {
            if (board[r][7].type == ROOK && board[r][7].color == p.color && !board[r][7].hasMoved) {
                if (board[r][5].type == PIECE_EMPTY && board[r][6].type == PIECE_EMPTY) {
                    if (!IsSquareAttacked(r, 5, opp, board) && !IsSquareAttacked(r, 6, opp, board)) {
                        Move m = {r, c, r, 6, false, true, false, false};
                        moves[(*count)++] = m;
                    }
                }
            }
            if (board[r][0].type == ROOK && board[r][0].color == p.color && !board[r][0].hasMoved) {
                if (board[r][1].type == PIECE_EMPTY && board[r][2].type == PIECE_EMPTY && board[r][3].type == PIECE_EMPTY) {
                    if (!IsSquareAttacked(r, 2, opp, board) && !IsSquareAttacked(r, 3, opp, board)) {
                        Move m = {r, c, r, 2, false, false, true, false};
                        moves[(*count)++] = m;
                    }
                }
            }
        }
    } else {
        int dr[8] = {-1, 1, 0, 0, -1, -1, 1, 1};
        int dc[8] = {0, 0, -1, 1, -1, 1, -1, 1};
        int startIdx = (p.type == BISHOP) ? 4 : 0;
        int endIdx   = (p.type == ROOK)   ? 4 : 8;

        for (int i = startIdx; i < endIdx; i++) {
            int nr = r + dr[i], nc = c + dc[i];
            while (IsInsideBoard(nr, nc)) {
                if (board[nr][nc].type == PIECE_EMPTY) {
                    AddMove(moves, count, r, c, nr, nc);
                } else {
                    if (board[nr][nc].color == opp) {
                        AddMove(moves, count, r, c, nr, nc);
                    }
                    break;
                }
                nr += dr[i];
                nc += dc[i];
            }
        }
    }
}

void SimulateMoveOnBoard(Move m, Piece tempBoard[8][8]) {
    memcpy(tempBoard, board, sizeof(board));
    Piece moving = tempBoard[m.fromRow][m.fromCol];
    tempBoard[m.toRow][m.toCol] = moving;
    tempBoard[m.fromRow][m.fromCol] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    if (m.isEnPassant) {
        tempBoard[m.fromRow][m.toCol] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    }
    if (m.isCastleKingSide) {
        tempBoard[m.fromRow][5] = tempBoard[m.fromRow][7];
        tempBoard[m.fromRow][7] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    }
    if (m.isCastleQueenSide) {
        tempBoard[m.fromRow][3] = tempBoard[m.fromRow][0];
        tempBoard[m.fromRow][0] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    }
}

void GenerateLegalMoves(int r, int c, Move moves[], int *count) {
    Move pseudo[64];
    int pseudoCount = 0;
    GeneratePseudoMoves(r, c, pseudo, &pseudoCount, true);
    *count = 0;
    Piece tempBoard[8][8];
    PieceColor color = board[r][c].color;
    for (int i = 0; i < pseudoCount; i++) {
        SimulateMoveOnBoard(pseudo[i], tempBoard);
        if (!IsInCheck(color, tempBoard)) {
            moves[(*count)++] = pseudo[i];
        }
    }
}

bool HasAnyLegalMoves(PieceColor color) {
    Move tempMoves[64];
    int tempCount = 0;
    for (int r = 0; r < 8; r++) {
        for (int c = 0; c < 8; c++) {
            if (board[r][c].color == color) {
                GenerateLegalMoves(r, c, tempMoves, &tempCount);
                if (tempCount > 0) return true;
            }
        }
    }
    return false;
}

void ExecuteMove(Move m) {
    Piece moving = board[m.fromRow][m.fromCol];
    moving.hasMoved = true;
    if (m.isEnPassant) {
        board[m.fromRow][m.toCol] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    }
    if (moving.type == PAWN && abs(m.toRow - m.fromRow) == 2) {
        epRow = (m.fromRow + m.toRow) / 2;
        epCol = m.fromCol;
    } else {
        epRow = -1;
        epCol = -1;
    }
    if (m.isCastleKingSide) {
        board[m.fromRow][5] = board[m.fromRow][7];
        board[m.fromRow][5].hasMoved = true;
        board[m.fromRow][7] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    } else if (m.isCastleQueenSide) {
        board[m.fromRow][3] = board[m.fromRow][0];
        board[m.fromRow][3].hasMoved = true;
        board[m.fromRow][0] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    }
    if (m.isPromotion) {
        moving.type = QUEEN;
    }
    board[m.toRow][m.toCol] = moving;
    board[m.fromRow][m.fromCol] = (Piece){PIECE_EMPTY, PIECE_NONE, false};
    currentTurn = OppositeColor(currentTurn);
    UpdateGameState();
}

void UpdateGameState(void) {
    bool inCheck = IsInCheck(currentTurn, board);
    bool hasMoves = HasAnyLegalMoves(currentTurn);
    if (!hasMoves) {
        if (inCheck) {
            gameState = STATE_CHECKMATE;
        } else {
            gameState = STATE_STALEMATE;
        }
    }
}

void DrawPieceVector(Piece p, int x, int y) {
    if (p.type == PIECE_EMPTY) return;
    int cx = x + TILE_SIZE / 2;
    int cy = y + TILE_SIZE / 2;
    Color fill = (p.color == PIECE_WHITE) ? (Color){245, 245, 245, 255} : (Color){35, 35, 40, 255};
    Color outline = (p.color == PIECE_WHITE) ? (Color){30, 30, 30, 255} : (Color){220, 220, 220, 255};
    DrawRectangle(cx - 22, cy + 20, 44, 8, fill);
    DrawRectangleLines(cx - 22, cy + 20, 44, 8, outline);
    switch (p.type) {
        case PAWN:
            DrawTriangle((Vector2){cx, cy - 10}, (Vector2){cx - 16, cy + 20}, (Vector2){cx + 16, cy + 20}, fill);
            DrawTriangleLines((Vector2){cx, cy - 10}, (Vector2){cx - 16, cy + 20}, (Vector2){cx + 16, cy + 20}, outline);
            DrawCircle(cx, cy - 14, 10, fill);
            DrawCircleLines(cx, cy - 14, 10, outline);
            break;
        case ROOK:
            DrawRectangle(cx - 15, cy - 14, 30, 34, fill);
            DrawRectangleLines(cx - 15, cy - 14, 30, 34, outline);
            DrawRectangle(cx - 18, cy - 22, 9, 8, fill);
            DrawRectangle(cx - 4,  cy - 22, 9, 8, fill);
            DrawRectangle(cx + 9,  cy - 22, 9, 8, fill);
            DrawRectangleLines(cx - 18, cy - 22, 9, 8, outline);
            DrawRectangleLines(cx - 4,  cy - 22, 9, 8, outline);
            DrawRectangleLines(cx + 9,  cy - 22, 9, 8, outline);
            break;
        case KNIGHT:
            DrawTriangle((Vector2){cx - 6, cy - 24}, (Vector2){cx - 16, cy + 20}, (Vector2){cx + 16, cy + 20}, fill);
            DrawTriangle((Vector2){cx - 6, cy - 24}, (Vector2){cx + 18, cy - 8}, (Vector2){cx + 4, cy + 4}, fill);
            DrawTriangleLines((Vector2){cx - 6, cy - 24}, (Vector2){cx - 16, cy + 20}, (Vector2){cx + 16, cy + 20}, outline);
            DrawCircle(cx - 2, cy - 12, 3, outline);
            break;
        case BISHOP:
            DrawEllipse(cx, cy + 2, 14, 20, fill);
            DrawEllipseLines(cx, cy + 2, 14, 20, outline);
            DrawCircle(cx, cy - 22, 5, fill);
            DrawCircleLines(cx, cy - 22, 5, outline);
            DrawLine(cx - 5, cy - 2, cx + 5, cy + 6, outline);
            break;
        case QUEEN:
            DrawTriangle((Vector2){cx - 18, cy - 18}, (Vector2){cx - 14, cy + 20}, (Vector2){cx, cy + 20}, fill);
            DrawTriangle((Vector2){cx, cy - 24}, (Vector2){cx - 10, cy + 20}, (Vector2){cx + 10, cy + 20}, fill);
            DrawTriangle((Vector2){cx + 18, cy - 18}, (Vector2){cx, cy + 20}, (Vector2){cx + 14, cy + 20}, fill);
            DrawCircle(cx - 18, cy - 20, 4, fill);
            DrawCircle(cx, cy - 26, 4, fill);
            DrawCircle(cx + 18, cy - 20, 4, fill);
            DrawCircleLines(cx - 18, cy - 20, 4, outline);
            DrawCircleLines(cx, cy - 26, 4, outline);
            DrawCircleLines(cx + 18, cy - 20, 4, outline);
            break;
        case KING:
            DrawRectangle(cx - 14, cy - 12, 28, 32, fill);
            DrawRectangleLines(cx - 14, cy - 12, 28, 32, outline);
            DrawRectangle(cx - 3, cy - 28, 6, 16, fill);
            DrawRectangle(cx - 8, cy - 23, 16, 6, fill);
            DrawRectangleLines(cx - 3, cy - 28, 6, 16, outline);
            DrawRectangleLines(cx - 8, cy - 23, 16, 6, outline);
            break;
        default:
            break;
    }
}

void DrawBoardAndUI(void) {
    Color lightSq = (Color){238, 238, 210, 255};
    Color darkSq  = (Color){118, 150, 86, 255};
    Color selSq   = (Color){246, 246, 105, 200};
    for (int r = 0; r < 8; r++) {
        for (int c = 0; c < 8; c++) {
            int x = BOARD_OFFSET_X + c * TILE_SIZE;
            int y = BOARD_OFFSET_Y + r * TILE_SIZE;
            Color sqColor = ((r + c) % 2 == 0) ? lightSq : darkSq;
            DrawRectangle(x, y, TILE_SIZE, TILE_SIZE, sqColor);
            if (r == selectedRow && c == selectedCol) {
                DrawRectangle(x, y, TILE_SIZE, TILE_SIZE, selSq);
            }
            if (board[r][c].type == KING && IsInCheck(board[r][c].color, board)) {
                DrawRectangle(x, y, TILE_SIZE, TILE_SIZE, (Color){230, 41, 55, 160});
            }
            DrawPieceVector(board[r][c], x, y);
        }
    }
    for (int i = 0; i < validMoveCount; i++) {
        int cx = BOARD_OFFSET_X + validMoves[i].toCol * TILE_SIZE + TILE_SIZE / 2;
        int cy = BOARD_OFFSET_Y + validMoves[i].toRow * TILE_SIZE + TILE_SIZE / 2;
        if (board[validMoves[i].toRow][validMoves[i].toCol].type != PIECE_EMPTY || validMoves[i].isEnPassant) {
            DrawRing((Vector2){cx, cy}, 30, 36, 0, 360, 32, (Color){0, 0, 0, 80});
        } else {
            DrawCircle(cx, cy, 12, (Color){0, 0, 0, 80});
        }
    }
    const char *statusText = "";
    Color statusColor = WHITE;
    if (gameState == STATE_CHECKMATE) {
        statusText = (currentTurn == PIECE_WHITE) ? "CHECKMATE! Black Wins! (Press R to Restart)"
            : "CHECKMATE! White Wins! (Press R to Restart)";
        statusColor = GOLD;
    } else if (gameState == STATE_STALEMATE) {
        statusText = "STALEMATE! Draw Game! (Press R to Restart)";
        statusColor = SKYBLUE;
    } else {
        if (IsInCheck(currentTurn, board)) {
            statusText = (currentTurn == PIECE_WHITE) ? "White's Turn - CHECK!" : "Black's Turn - CHECK!";
            statusColor = RED;
        } else {
            statusText = (currentTurn == PIECE_WHITE) ? "White's Turn" : "Black's Turn";
        }
    }
    DrawText(statusText, BOARD_OFFSET_X, 20, 22, statusColor);
    DrawText("Press [R] to Reset Board", BOARD_OFFSET_X, WINDOW_HEIGHT - 35, 18, LIGHTGRAY);
}
