
import pygame
import random
import sys
import math
from enum import Enum

# 初始化pygame字体
pygame.font.init()

# ==================== 全局常量配置 ====================
# 窗口设置（放大尺寸）
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 950
BOARD_SIZE = 700
BOARD_CENTER = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 60)
CELL_SIZE = 50

# 获取系统中文字体
def get_chinese_font(size=24):
    font_names = ['microsoftyahei', 'simhei', 'simsun', 'Arial Unicode MS', 'DejaVu Sans']
    for name in font_names:
        try:
            font = pygame.font.SysFont(name, size)
            return font
        except:
            continue
    return pygame.font.Font(None, size)

def init_fonts():
    global CHINESE_FONT, CHINESE_FONT_SMALL, CHINESE_FONT_LARGE
    CHINESE_FONT = get_chinese_font(24)
    CHINESE_FONT_SMALL = get_chinese_font(20)
    CHINESE_FONT_LARGE = get_chinese_font(36)

# 颜色定义 (柔和商务风格)
COLORS = {
    'RED': (210, 70, 70),
    'YELLOW': (210, 170, 70),
    'BLUE': (70, 110, 190),
    'GREEN': (70, 160, 110),
    'WHITE': (245, 245, 245),
    'BLACK': (60, 60, 60),
    'GRAY': (200, 200, 200),
    'LIGHT_GRAY': (235, 235, 235),
    'DARK_GRAY': (150, 150, 150),
    'BG_COLOR': (240, 240, 245),
    'BOARD_BG': (250, 250, 250),
    'INFO_BG': (230, 230, 235),
    'GOLD': (218, 165, 32)
}

# 玩家颜色顺序
PLAYER_COLORS = ['RED', 'YELLOW', 'BLUE', 'GREEN']
PLAYER_NAMES = {
    'RED': '红方',
    'YELLOW': '黄方',
    'BLUE': '蓝方',
    'GREEN': '绿方'
}

# 游戏状态
class GameState(Enum):
    WAITING = 0
    ROLLING = 1
    MOVING = 2
    ANIMATING = 3
    GAME_OVER = 4

# 棋子状态
class PieceState(Enum):
    IN_AIRPORT = 0
    ON_TRACK = 1
    IN_HOME_STRETCH = 2
    FINISHED = 3

# ==================== 棋盘坐标系统 ====================
class BoardGeometry:
    """棋盘几何坐标计算"""
    
    @staticmethod
    def get_airport_positions():
        """获取四个机场的位置（放在四个角落，不遮挡跑道）"""
        half_board = BOARD_SIZE // 2
        offset = 80  # 机场中心向四个角落偏移
        return {
            'RED': (BOARD_CENTER[0] - half_board + offset, BOARD_CENTER[1] - half_board + offset),
            'YELLOW': (BOARD_CENTER[0] + half_board - offset, BOARD_CENTER[1] - half_board + offset),
            'BLUE': (BOARD_CENTER[0] + half_board - offset, BOARD_CENTER[1] + half_board - offset),
            'GREEN': (BOARD_CENTER[0] - half_board + offset, BOARD_CENTER[1] + half_board - offset)
        }
    
    @staticmethod
    def get_pieces_in_airport(color):
        """获取机场内4个棋子的位置（更紧凑排列）"""
        airport_pos = BoardGeometry.get_airport_positions()[color]
        positions = []
        for i in range(4):
            dx = (i % 2 - 0.5) * 35
            dy = (i // 2 - 0.5) * 35
            positions.append((airport_pos[0] + dx, airport_pos[1] + dy))
        return positions
    
    @staticmethod
    def generate_main_track():
        """生成主跑道52个格子的坐标（修正版，避免重叠）"""
        track = []
        center_x, center_y = BOARD_CENTER
        half_board = BOARD_SIZE // 2
        cell_size = CELL_SIZE
        
        # 四边的边界坐标
        left = center_x - half_board + 3 * cell_size
        right = center_x + half_board - 3 * cell_size
        top = center_y - half_board + 3 * cell_size
        bottom = center_y + half_board - 3 * cell_size
        
        # ===== 左边跑道 (绿方 -> 红方) - 第0-12格
        # 从左下角向上，共13格
        for i in range(13):
            x = left
            y = bottom - i * cell_size
            track.append((x, y))
        
        # ===== 上边跑道 (红方 -> 黄方) - 第13-25格
        # 从左上角向右，共13格
        for i in range(1, 14):
            x = left + i * cell_size
            y = top
            track.append((x, y))
        
        # ===== 右边跑道 (黄方 -> 蓝方) - 第26-38格
        # 从右上角向下，共13格
        for i in range(1, 14):
            x = right
            y = top + i * cell_size
            track.append((x, y))
        
        # ===== 下边跑道 (蓝方 -> 绿方) - 第39-51格
        # 从右下角向左，共13格
        for i in range(1, 14):
            x = right - i * cell_size
            y = bottom
            track.append((x, y))
        
        return track
    
    @staticmethod
    def get_start_position(color):
        """获取各颜色的起飞位置"""
        offsets = {
            'RED': 13,
            'YELLOW': 0,
            'BLUE': 39,
            'GREEN': 26
        }
        return offsets[color]
    
    @staticmethod
    def get_home_stretch_start(color):
        """获取各颜色回家通道入口位置"""
        offsets = {
            'RED': 50,
            'YELLOW': 11,
            'BLUE': 37,
            'GREEN': 24
        }
        return offsets[color]
    
    @staticmethod
    def get_home_stretch_positions(color):
        """获取回家通道的位置（6个格子，最后是终点前一步）"""
        center_x, center_y = BOARD_CENTER
        positions = []
        
        if color == 'RED':
            # 红方：上边跑道第50格 -> 向左拐入回家通道，朝向中心
            for i in range(6):
                x = center_x - 2.5 * CELL_SIZE + i * (CELL_SIZE * 0.8)
                y = center_y - 2.5 * CELL_SIZE
                positions.append((x, y))
        elif color == 'YELLOW':
            # 黄方：右边跑道第11格 -> 向上拐入回家通道，朝向中心
            for i in range(6):
                x = center_x + 2.5 * CELL_SIZE
                y = center_y - 2.5 * CELL_SIZE + i * (CELL_SIZE * 0.8)
                positions.append((x, y))
        elif color == 'BLUE':
            # 蓝方：下边跑道第37格 -> 向右拐入回家通道，朝向中心
            for i in range(6):
                x = center_x + 2.5 * CELL_SIZE - i * (CELL_SIZE * 0.8)
                y = center_y + 2.5 * CELL_SIZE
                positions.append((x, y))
        elif color == 'GREEN':
            # 绿方：左边跑道第24格 -> 向下拐入回家通道，朝向中心
            for i in range(6):
                x = center_x - 2.5 * CELL_SIZE
                y = center_y + 2.5 * CELL_SIZE - i * (CELL_SIZE * 0.8)
                positions.append((x, y))
        
        return positions
    
    @staticmethod
    def get_finish_position():
        """获取终点位置"""
        return BOARD_CENTER
    
    @staticmethod
    def get_safe_zones():
        """获取安全区格子索引"""
        return {0, 13, 26, 39, 4, 9, 17, 22, 30, 35, 43, 48}
    
    @staticmethod
    def get_jump_positions(color):
        """获取各颜色的跳跃格子"""
        start = BoardGeometry.get_start_position(color)
        jumps = []
        for i in range(4):
            pos = (start + i * 13) % 52
            jumps.append(pos)
        return jumps

# ==================== 棋子类 ====================
class Piece:
    """棋子类"""
    
    def __init__(self, color, index):
        self.color = color
        self.index = index
        self.state = PieceState.IN_AIRPORT
        self.track_position = 0
        self.home_stretch_position = 0
        self.x, self.y = BoardGeometry.get_pieces_in_airport(color)[index]
        self.start_x = self.x
        self.start_y = self.y
        self.target_x = self.x
        self.target_y = self.y
        self.is_animating = False
        self.animation_progress = 0
        self.animation_speed = 0.12
    
    def reset(self):
        """重置棋子到机场"""
        self.state = PieceState.IN_AIRPORT
        self.track_position = 0
        self.home_stretch_position = 0
        airport_pos = BoardGeometry.get_pieces_in_airport(self.color)[self.index]
        self.x, self.y = airport_pos
        self.start_x = self.x
        self.start_y = self.y
        self.target_x = self.x
        self.target_y = self.y
        self.is_animating = False
        self.animation_progress = 0
    
    def get_current_position(self):
        """获取棋子当前的逻辑位置"""
        if self.state == PieceState.IN_AIRPORT:
            return None
        elif self.state == PieceState.ON_TRACK:
            return self.track_position
        elif self.state == PieceState.IN_HOME_STRETCH:
            return f"home_{self.home_stretch_position}"
        else:
            return "finished"
    
    def start_animation(self, target_x, target_y):
        """开始移动动画"""
        self.start_x = self.x
        self.start_y = self.y
        self.target_x = target_x
        self.target_y = target_y
        self.is_animating = True
        self.animation_progress = 0
    
    def update_animation(self):
        """更新动画状态（使用缓动函数实现平滑移动）"""
        if not self.is_animating:
            return False
        
        self.animation_progress += self.animation_speed
        if self.animation_progress >= 1.0:
            self.x = self.target_x
            self.y = self.target_y
            self.is_animating = False
            self.animation_progress = 0
            return True
        
        # 使用平滑缓动函数
        t = self.animation_progress
        t = t * t * (3 - 2 * t)  # smoothstep
        
        # 计算当前位置
        self.x = self.start_x + (self.target_x - self.start_x) * t
        self.y = self.start_y + (self.target_y - self.start_y) * t
        return False
    
    def draw(self, screen):
        """绘制棋子"""
        color_rgb = COLORS[self.color]
        size = 20  # 放大棋子
        
        # 棋子阴影
        pygame.draw.circle(screen, (80, 80, 80, 100), 
                         (int(self.x) + 4, int(self.y) + 4), size)
        
        # 棋子主体
        pygame.draw.circle(screen, color_rgb, 
                         (int(self.x), int(self.y)), size)
        
        # 棋子高光
        pygame.draw.circle(screen, (255, 255, 255, 150), 
                         (int(self.x) - 5, int(self.y) - 5), 7)
        
        # 棋子边框
        pygame.draw.circle(screen, COLORS['BLACK'], 
                         (int(self.x), int(self.y)), size, 2)
        
        # 棋子编号
        if self.state != PieceState.FINISHED:
            text = CHINESE_FONT_SMALL.render(str(self.index + 1), True, COLORS['WHITE'])
            text_rect = text.get_rect(center=(int(self.x), int(self.y)))
            screen.blit(text, text_rect)

# ==================== 玩家类 ====================
class Player:
    """玩家类"""
    
    def __init__(self, color, is_ai=False):
        self.color = color
        self.name = PLAYER_NAMES[color]
        self.is_ai = is_ai
        self.pieces = [Piece(color, i) for i in range(4)]
        self.finished_pieces = 0
        self.rank = None
    
    def reset(self):
        """重置玩家状态"""
        for piece in self.pieces:
            piece.reset()
        self.finished_pieces = 0
        self.rank = None
    
    def get_movable_pieces(self, dice_value):
        """获取可以移动的棋子列表"""
        movable = []
        start_pos = BoardGeometry.get_start_position(self.color)
        home_start = BoardGeometry.get_home_stretch_start(self.color)
        
        for piece in self.pieces:
            if piece.state == PieceState.IN_AIRPORT:
                if dice_value == 6:
                    movable.append(piece)
            elif piece.state == PieceState.ON_TRACK:
                movable.append(piece)
            elif piece.state == PieceState.IN_HOME_STRETCH:
                if piece.home_stretch_position + dice_value <= 5:
                    movable.append(piece)
        
        return movable
    
    def get_piece_world_position(self, piece):
        """获取棋子的世界坐标"""
        if piece.state == PieceState.IN_AIRPORT:
            return BoardGeometry.get_pieces_in_airport(self.color)[piece.index]
        elif piece.state == PieceState.ON_TRACK:
            track = BoardGeometry.generate_main_track()
            return track[piece.track_position]
        elif piece.state == PieceState.IN_HOME_STRETCH:
            home_track = BoardGeometry.get_home_stretch_positions(self.color)
            return home_track[piece.home_stretch_position]
        else:
            return BoardGeometry.get_finish_position()

# ==================== AI智能系统 ====================
class AISystem:
    """AI智能决策系统"""
    
    @staticmethod
    def choose_best_piece(player, dice_value, all_players):
        """选择最优棋子移动"""
        movable_pieces = player.get_movable_pieces(dice_value)
        if not movable_pieces:
            return None
        
        scores = []
        for piece in movable_pieces:
            score = AISystem.evaluate_move(player, piece, dice_value, all_players)
            scores.append((piece, score))
        
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[0][0]
    
    @staticmethod
    def evaluate_move(player, piece, dice_value, all_players):
        """评估移动的得分"""
        score = 0
        color = player.color
        start_pos = BoardGeometry.get_start_position(color)
        home_start = BoardGeometry.get_home_stretch_start(color)
        safe_zones = BoardGeometry.get_safe_zones()
        
        # 情况1: 起飞
        if piece.state == PieceState.IN_AIRPORT:
            score += 100
        
        # 情况2: 踩子
        if piece.state == PieceState.ON_TRACK:
            new_pos = (piece.track_position + dice_value) % 52
            for other_player in all_players:
                if other_player.color != color:
                    for other_piece in other_player.pieces:
                        if other_piece.state == PieceState.ON_TRACK and other_piece.track_position == new_pos:
                            if new_pos not in safe_zones:
                                score += 200
        
        # 情况3: 回家
        if piece.state == PieceState.ON_TRACK:
            distance_to_home = (home_start - piece.track_position) % 52
            if distance_to_home <= dice_value and dice_value - distance_to_home <= 5:
                score += 150
        
        # 情况4: 跳跃
        if piece.state == PieceState.ON_TRACK:
            jumps = BoardGeometry.get_jump_positions(color)
            new_pos = (piece.track_position + dice_value) % 52
            if new_pos in jumps:
                score += 80
        
        # 情况5: 进入安全区
        if piece.state == PieceState.ON_TRACK:
            new_pos = (piece.track_position + dice_value) % 52
            if new_pos in safe_zones:
                score += 50
        
        # 情况6: 接近终点
        if piece.state == PieceState.IN_HOME_STRETCH:
            if piece.home_stretch_position + dice_value == 5:
                score += 300
        
        # 情况7: 躲避危险
        if piece.state == PieceState.ON_TRACK:
            current_danger = AISystem.check_danger(piece, player, all_players)
            new_piece = Piece(color, piece.index)
            new_piece.state = PieceState.ON_TRACK
            new_piece.track_position = (piece.track_position + dice_value) % 52
            new_danger = AISystem.check_danger(new_piece, player, all_players)
            if current_danger and not new_danger:
                score += 120
            elif not current_danger and new_danger:
                score -= 100
        
        # 基础分：优先移动靠前的棋子
        if piece.state == PieceState.ON_TRACK:
            score += piece.track_position * 0.5
        
        return score
    
    @staticmethod
    def check_danger(piece, player, all_players):
        """检查棋子是否处于危险位置"""
        if piece.state != PieceState.ON_TRACK:
            return False
        
        safe_zones = BoardGeometry.get_safe_zones()
        if piece.track_position in safe_zones:
            return False
        
        for other_player in all_players:
            if other_player.color != player.color:
                for other_piece in other_player.pieces:
                    if other_piece.state == PieceState.ON_TRACK:
                        distance = (piece.track_position - other_piece.track_position) % 52
                        if 1 <= distance <= 6:
                            return True
        return False

# ==================== 游戏引擎 ====================
class GameEngine:
    """游戏核心引擎"""
    
    def __init__(self):
        self.players = []
        self.current_player_index = 0
        self.dice_value = 0
        self.game_state = GameState.WAITING
        self.consecutive_sixes = 0
        self.message = "点击骰子开始游戏"
        self.main_track = BoardGeometry.generate_main_track()
        self.animating_pieces = []
        self.winners = []
        self.dice_rolling = False
        self.dice_animation_frame = 0
        
    def initialize(self):
        """初始化游戏"""
        self.players = [
            Player('RED', is_ai=False),
            Player('YELLOW', is_ai=True),
            Player('BLUE', is_ai=True),
            Player('GREEN', is_ai=True)
        ]
        self.current_player_index = 0
        self.dice_value = 0
        self.game_state = GameState.WAITING
        self.consecutive_sixes = 0
        self.message = "红方回合，点击骰子"
        self.winners = []
        self.just_moved_dice_value = 0
    
    def reset_game(self):
        """重置游戏"""
        for player in self.players:
            player.reset()
        self.current_player_index = 0
        self.dice_value = 0
        self.game_state = GameState.WAITING
        self.consecutive_sixes = 0
        self.message = "红方回合，点击骰子"
        self.winners = []
        self.just_moved_dice_value = 0
    
    def roll_dice(self):
        """掷骰子 - 标准飞行棋规则"""
        if self.game_state not in [GameState.WAITING, GameState.ROLLING]:
            return
        
        current_player = self.players[self.current_player_index]
        
        # 实际掷骰子
        self.dice_value = random.randint(1, 6)
        self.game_state = GameState.ROLLING
        
        # 处理6点规则
        if self.dice_value == 6:
            self.consecutive_sixes += 1
            if self.consecutive_sixes >= 3:
                # 连投3次6，跳过回合
                self.message = f"{current_player.name}连投3次6，跳过回合"
                self.consecutive_sixes = 0
                self.dice_value = 0
                pygame.time.set_timer(pygame.USEREVENT + 1, 1500, 1)
                return
            self.message = f"{current_player.name}掷出6点！"
        else:
            self.message = f"{current_player.name}掷出{self.dice_value}点"
            self.consecutive_sixes = 0
        
        # 检查可移动棋子
        movable = current_player.get_movable_pieces(self.dice_value)
        
        if not movable:
            # 无可移动棋子
            all_in_airport = all(p.state == PieceState.IN_AIRPORT for p in current_player.pieces)
            
            if all_in_airport:
                self.message += "，需要掷出6才能起飞"
            else:
                self.message += "，无可移动棋子"
            
            # 6点即使无可移动也可以再投，除非是因为都在机场
            if self.dice_value == 6 and self.consecutive_sixes < 3:
                self.game_state = GameState.WAITING
                self.message += "，可以再投一次"
                if current_player.is_ai:
                    pygame.time.set_timer(pygame.USEREVENT + 2, 800, 1)
            else:
                # 切换玩家
                pygame.time.set_timer(pygame.USEREVENT + 1, 1200, 1)
        else:
            # 有可移动棋子
            if self.dice_value == 6:
                self.message += "，移动后可再投一次"
            else:
                self.message += "，点击棋子移动"
            
            if current_player.is_ai:
                pygame.time.set_timer(pygame.USEREVENT + 2, 800, 1)
    
    def move_piece(self, piece):
        """移动棋子"""
        current_player = self.players[self.current_player_index]
        
        if piece not in current_player.get_movable_pieces(self.dice_value):
            return False
        
        self.game_state = GameState.MOVING
        self.animating_pieces = [piece]
        # 保存当前骰子值用于动画完成后的判断，不立即重置
        self.just_moved_dice_value = self.dice_value
        
        # 情况1: 从机场起飞
        if piece.state == PieceState.IN_AIRPORT:
            piece.state = PieceState.ON_TRACK
            piece.track_position = BoardGeometry.get_start_position(piece.color)
            target_pos = self.main_track[piece.track_position]
            piece.start_animation(target_pos[0], target_pos[1])
            self.message = f"{current_player.name}棋子起飞！"
            pygame.time.set_timer(pygame.USEREVENT + 3, 100, 1)
            return True
        
        # 情况2: 在主跑道上移动
        if piece.state == PieceState.ON_TRACK:
            old_pos = piece.track_position
            new_pos = (old_pos + self.dice_value) % 52
            home_start = BoardGeometry.get_home_stretch_start(piece.color)
            
            # 检查是否进入回家通道
            distance_to_home = (home_start - old_pos) % 52
            if distance_to_home <= self.dice_value:
                home_steps = self.dice_value - distance_to_home
                if home_steps <= 5:
                    # 进入回家通道
                    piece.state = PieceState.IN_HOME_STRETCH
                    piece.home_stretch_position = home_steps - 1
                    home_track = BoardGeometry.get_home_stretch_positions(piece.color)
                    target_pos = home_track[piece.home_stretch_position]
                    piece.start_animation(target_pos[0], target_pos[1])
                    self.message = f"{current_player.name}进入回家通道！"
                    pygame.time.set_timer(pygame.USEREVENT + 3, 100, 1)
                    return True
            
            # 正常移动
            piece.track_position = new_pos
            target_pos = self.main_track[new_pos]
            piece.start_animation(target_pos[0], target_pos[1])
            
            # 检查跳跃
            jumps = BoardGeometry.get_jump_positions(piece.color)
            if new_pos in jumps:
                self.message = f"{current_player.name}踩到跳跃格！"
            else:
                self.message = f"{current_player.name}棋子移动"
            
            pygame.time.set_timer(pygame.USEREVENT + 3, 100, 1)
            return True
        
        # 情况3: 在回家通道移动
        if piece.state == PieceState.IN_HOME_STRETCH:
            new_home_pos = piece.home_stretch_position + self.dice_value
            home_track = BoardGeometry.get_home_stretch_positions(piece.color)
            
            if new_home_pos == 5:
                # 到达终点
                piece.state = PieceState.FINISHED
                piece.home_stretch_position = 5
                current_player.finished_pieces += 1
                target_pos = BoardGeometry.get_finish_position()
                piece.start_animation(target_pos[0], target_pos[1])
                self.message = f"{current_player.name}棋子到达终点！"
                
                # 检查是否获胜
                if current_player.finished_pieces == 4:
                    if current_player.color not in self.winners:
                        self.winners.append(current_player.color)
                        current_player.rank = len(self.winners)
                        if len(self.winners) == 3:
                            # 游戏结束
                            for p in self.players:
                                if p.color not in self.winners:
                                    self.winners.append(p.color)
                                    p.rank = 4
                            self.game_state = GameState.GAME_OVER
                            self.message = "游戏结束！"
                
                pygame.time.set_timer(pygame.USEREVENT + 3, 100, 1)
                return True
            else:
                piece.home_stretch_position = new_home_pos
                target_pos = home_track[new_home_pos]
                piece.start_animation(target_pos[0], target_pos[1])
                self.message = f"{current_player.name}在回家通道移动"
                pygame.time.set_timer(pygame.USEREVENT + 3, 100, 1)
                return True
        
        return False
    
    def check_captures(self, moved_piece):
        """检查是否踩子"""
        if moved_piece.state != PieceState.ON_TRACK:
            return
        
        safe_zones = BoardGeometry.get_safe_zones()
        if moved_piece.track_position in safe_zones:
            return
        
        captured = []
        for player in self.players:
            if player.color != moved_piece.color:
                for piece in player.pieces:
                    if piece.state == PieceState.ON_TRACK and piece.track_position == moved_piece.track_position:
                        captured.append(piece)
        
        for piece in captured:
            piece.reset()
            self.message = f"{PLAYER_NAMES[moved_piece.color]}踩了{PLAYER_NAMES[piece.color]}的棋子！"
    
    def check_jump(self, piece):
        """检查是否跳跃（经典飞行棋跳跃4格）"""
        if piece.state != PieceState.ON_TRACK:
            return False
        
        jumps = BoardGeometry.get_jump_positions(piece.color)
        if piece.track_position in jumps:
            # 跳到下一个同色格（向前4格）
            old_pos = piece.track_position
            piece.track_position = (piece.track_position + 4) % 52
            target_pos = self.main_track[piece.track_position]
            piece.start_animation(target_pos[0], target_pos[1])
            self.message = f"{PLAYER_NAMES[piece.color]}跳跃！"
            return True
        return False
    
    def next_player(self):
        """切换到下一个玩家"""
        if self.game_state == GameState.GAME_OVER:
            return
        
        self.current_player_index = (self.current_player_index + 1) % 4
        current_player = self.players[self.current_player_index]
        
        # 检查玩家是否已经完成
        if current_player.finished_pieces == 4:
            self.next_player()
            return
        
        self.game_state = GameState.WAITING
        self.dice_value = 0
        
        if current_player.is_ai:
            self.message = f"{current_player.name}思考中..."
            pygame.time.set_timer(pygame.USEREVENT + 2, 500, 1)
        else:
            self.message = f"{current_player.name}回合，点击骰子"

# ==================== 游戏渲染器 ====================
class GameRenderer:
    """游戏渲染器"""
    
    def __init__(self, screen, game_engine):
        self.screen = screen
        self.engine = game_engine
    
    def draw(self):
        """绘制整个游戏"""
        self.screen.fill(COLORS['BG_COLOR'])
        
        # 绘制信息栏
        self.draw_info_bar()
        
        # 绘制棋盘
        self.draw_board()
        
        # 绘制棋子
        self.draw_pieces()
        
        # 绘制骰子
        self.draw_dice()
        
        # 绘制游戏结束弹窗
        if self.engine.game_state == GameState.GAME_OVER:
            self.draw_game_over()
    
    def draw_info_bar(self):
        """绘制顶部信息栏"""
        info_rect = pygame.Rect(0, 0, WINDOW_WIDTH, 80)
        pygame.draw.rect(self.screen, COLORS['INFO_BG'], info_rect)
        pygame.draw.line(self.screen, COLORS['GRAY'], 
                        (0, 80), (WINDOW_WIDTH, 80), 2)
        
        # 当前玩家指示
        current_player = self.engine.players[self.engine.current_player_index]
        player_color = COLORS[current_player.color]
        
        # 绘制玩家状态
        for i, player in enumerate(self.engine.players):
            x = 50 + i * 200
            y = 20
            
            # 玩家颜色框
            pygame.draw.rect(self.screen, COLORS[player.color], 
                           (x, y, 30, 30), border_radius=5)
            pygame.draw.rect(self.screen, COLORS['BLACK'], 
                           (x, y, 30, 30), 2, border_radius=5)
            
            # 高亮当前玩家
            if i == self.engine.current_player_index:
                pygame.draw.rect(self.screen, COLORS['BLACK'], 
                               (x - 3, y - 3, 36, 36), 3, border_radius=7)
            
            # 玩家名称和完成数
            status = f"{player.name}: {player.finished_pieces}/4"
            text = CHINESE_FONT.render(status, True, COLORS['BLACK'])
            self.screen.blit(text, (x + 40, y + 5))
            
            # AI标识
            if player.is_ai:
                ai_text = CHINESE_FONT_SMALL.render("(AI)", True, COLORS['DARK_GRAY'])
                self.screen.blit(ai_text, (x + 40, y + 28))
        
        # 消息提示
        msg_text = CHINESE_FONT.render(self.engine.message, True, COLORS['BLACK'])
        msg_rect = msg_text.get_rect(center=(WINDOW_WIDTH // 2, 65))
        self.screen.blit(msg_text, msg_rect)
    
    def draw_board(self):
        """绘制棋盘"""
        center_x, center_y = BOARD_CENTER
        half_board = BOARD_SIZE // 2
        
        # 棋盘背景
        board_rect = pygame.Rect(center_x - half_board, center_y - half_board,
                                BOARD_SIZE, BOARD_SIZE)
        pygame.draw.rect(self.screen, COLORS['BOARD_BG'], board_rect, 
                        border_radius=20)
        pygame.draw.rect(self.screen, COLORS['GRAY'], board_rect, 3, 
                        border_radius=20)
        
        # 绘制四个机场
        self.draw_airports()
        
        # 绘制主跑道
        self.draw_main_track()
        
        # 绘制回家通道
        self.draw_home_stretches()
        
        # 绘制终点
        self.draw_finish()
    
    def draw_airports(self):
        """绘制四个机场"""
        airport_positions = BoardGeometry.get_airport_positions()
        
        for color, pos in airport_positions.items():
            # 机场背景
            pygame.draw.circle(self.screen, COLORS[color], 
                             (int(pos[0]), int(pos[1])), 60)
            pygame.draw.circle(self.screen, COLORS['WHITE'], 
                             (int(pos[0]), int(pos[1])), 60, 3)
            
            # 机场内部格子
            for i in range(4):
                dx = (i % 2 - 0.5) * 50
                dy = (i // 2 - 0.5) * 50
                pygame.draw.circle(self.screen, COLORS['WHITE'],
                                 (int(pos[0] + dx), int(pos[1] + dy)), 18)
                pygame.draw.circle(self.screen, COLORS[color],
                                 (int(pos[0] + dx), int(pos[1] + dy)), 18, 2)
    
    def draw_main_track(self):
        """绘制主跑道"""
        track = self.engine.main_track
        safe_zones = BoardGeometry.get_safe_zones()
        
        for i, pos in enumerate(track):
            # 确定格子颜色
            color_idx = i % 4
            cell_color = [COLORS['RED'], COLORS['YELLOW'], 
                         COLORS['BLUE'], COLORS['GREEN']][color_idx]
            cell_color = tuple(min(255, c + 60) for c in cell_color)
            
            # 安全区特殊颜色
            if i in safe_zones:
                cell_color = COLORS['LIGHT_GRAY']
            
            # 绘制格子
            pygame.draw.circle(self.screen, cell_color, 
                             (int(pos[0]), int(pos[1])), 16)
            pygame.draw.circle(self.screen, COLORS['GRAY'], 
                             (int(pos[0]), int(pos[1])), 16, 1)
    
    def draw_home_stretches(self):
        """绘制回家通道"""
        for color in PLAYER_COLORS:
            positions = BoardGeometry.get_home_stretch_positions(color)
            for i, pos in enumerate(positions):
                # 渐变颜色
                alpha = 0.6 + i * 0.08
                cell_color = tuple(int(c * alpha) for c in COLORS[color])
                pygame.draw.circle(self.screen, cell_color,
                                 (int(pos[0]), int(pos[1])), 16)
                pygame.draw.circle(self.screen, COLORS['WHITE'],
                                 (int(pos[0]), int(pos[1])), 16, 1)
    
    def draw_finish(self):
        """绘制终点"""
        center = BoardGeometry.get_finish_position()
        
        # 终点外环
        pygame.draw.circle(self.screen, COLORS['GOLD'] if 'GOLD' in COLORS else (218, 165, 32),
                         center, 30)
        pygame.draw.circle(self.screen, COLORS['WHITE'], center, 25)
        
        # 终点十字
        pygame.draw.line(self.screen, COLORS['RED'],
                        (center[0] - 15, center[1]),
                        (center[0] + 15, center[1]), 4)
        pygame.draw.line(self.screen, COLORS['BLUE'],
                        (center[0], center[1] - 15),
                        (center[0], center[1] + 15), 4)
    
    def draw_pieces(self):
        """绘制所有棋子（处理重叠）"""
        # 先收集所有棋子及其位置
        piece_positions = {}
        all_pieces = []
        for player in self.engine.players:
            for piece in player.pieces:
                pos_key = (round(piece.x, 1), round(piece.y, 1))
                if pos_key not in piece_positions:
                    piece_positions[pos_key] = []
                piece_positions[pos_key].append(piece)
                all_pieces.append((piece, pos_key))
        
        # 绘制棋子，同一位置的错开显示
        for piece, pos_key in all_pieces:
            same_pos_pieces = piece_positions[pos_key]
            if len(same_pos_pieces) > 1:
                # 计算偏移量（让同一位置的棋子错开）
                idx = same_pos_pieces.index(piece)
                total = len(same_pos_pieces)
                # 按圆形散开
                angle = (idx / total) * 2 * math.pi
                offset_x = math.cos(angle) * 10
                offset_y = math.sin(angle) * 10
                # 临时保存原始位置
                original_x, original_y = piece.x, piece.y
                piece.x += offset_x
                piece.y += offset_y
                piece.draw(self.screen)
                piece.x, piece.y = original_x, original_y
            else:
                piece.draw(self.screen)
    
    def draw_dice(self):
        """绘制骰子"""
        dice_x = WINDOW_WIDTH - 80
        dice_y = WINDOW_HEIGHT - 80
        
        # 骰子背景（80x80，便于点击）
        pygame.draw.rect(self.screen, COLORS['WHITE'],
                        (dice_x - 40, dice_y - 40, 80, 80), border_radius=12)
        pygame.draw.rect(self.screen, COLORS['BLACK'],
                        (dice_x - 40, dice_y - 40, 80, 80), 3, border_radius=12)
        
        # 骰子点数
        if self.engine.dice_value > 0:
            self.draw_dice_points(dice_x, dice_y, self.engine.dice_value)
        else:
            text = CHINESE_FONT_LARGE.render("?", True, COLORS['GRAY'])
            text_rect = text.get_rect(center=(dice_x, dice_y))
            self.screen.blit(text, text_rect)
        
        # 提示文字
        hint = CHINESE_FONT.render("点击掷骰子", True, COLORS['BLACK'])
        hint_rect = hint.get_rect(center=(dice_x, dice_y + 60))
        self.screen.blit(hint, hint_rect)
    
    def draw_dice_points(self, x, y, value):
        """绘制骰子点数"""
        dot_color = COLORS['BLACK']
        dot_radius = 6
        offset = 15
        
        positions = {
            1: [(0, 0)],
            2: [(-offset, -offset), (offset, offset)],
            3: [(-offset, -offset), (0, 0), (offset, offset)],
            4: [(-offset, -offset), (offset, -offset), 
                (-offset, offset), (offset, offset)],
            5: [(-offset, -offset), (offset, -offset), (0, 0),
                (-offset, offset), (offset, offset)],
            6: [(-offset, -offset), (offset, -offset),
                (-offset, 0), (offset, 0),
                (-offset, offset), (offset, offset)]
        }
        
        for dx, dy in positions[value]:
            pygame.draw.circle(self.screen, dot_color,
                             (int(x + dx), int(y + dy)), dot_radius)
    
    def draw_game_over(self):
        """绘制游戏结束弹窗"""
        popup_rect = pygame.Rect(WINDOW_WIDTH//2 - 220, WINDOW_HEIGHT//2 - 170,
                                440, 340)
        pygame.draw.rect(self.screen, COLORS['WHITE'], popup_rect, border_radius=15)
        pygame.draw.rect(self.screen, COLORS['BLACK'], popup_rect, 3, border_radius=15)
        
        # 标题
        title = CHINESE_FONT_LARGE.render("游戏结束", True, COLORS['BLACK'])
        title_rect = title.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 - 120))
        self.screen.blit(title, title_rect)
        
        # 排名
        for i, color in enumerate(self.engine.winners):
            player = None
            for p in self.engine.players:
                if p.color == color:
                    player = p
                    break
            
            rank_text = f"第{i+1}名: {player.name}"
            text = CHINESE_FONT.render(rank_text, True, COLORS[color])
            text_rect = text.get_rect(center=(WINDOW_WIDTH//2, 
                                             WINDOW_HEIGHT//2 - 50 + i * 45))
            self.screen.blit(text, text_rect)
        
        # 重新开始按钮
        btn_rect = pygame.Rect(WINDOW_WIDTH//2 - 90, WINDOW_HEIGHT//2 + 100,
                              180, 45)
        pygame.draw.rect(self.screen, COLORS['GREEN'], btn_rect, border_radius=10)
        pygame.draw.rect(self.screen, COLORS['BLACK'], btn_rect, 2, border_radius=10)
        
        btn_text = CHINESE_FONT.render("重新开始", True, COLORS['WHITE'])
        btn_text_rect = btn_text.get_rect(center=btn_rect.center)
        self.screen.blit(btn_text, btn_text_rect)

# ==================== 主游戏类 ====================
class AeroplaneChess:
    """飞行棋主游戏"""
    
    def __init__(self):
        pygame.init()
        pygame.font.init()
        init_fonts()  # 初始化中文字体
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("四人飞行棋")
        self.clock = pygame.time.Clock()
        self.engine = GameEngine()
        self.renderer = GameRenderer(self.screen, self.engine)
        self.running = True
    
    def run(self):
        """游戏主循环"""
        try:
            self.engine.initialize()
            
            while self.running:
                self.handle_events()
                self.update()
                self.render()
                self.clock.tick(60)
        
        except Exception as e:
            print(f"游戏发生错误: {e}")
            import traceback
            traceback.print_exc()
        finally:
            pygame.quit()
            sys.exit()
    
    def handle_events(self):
        """处理事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.handle_click(event.pos)
            
            elif event.type == pygame.USEREVENT + 1:
                # 无可移动棋子，自动切换
                self.engine.next_player()
            
            elif event.type == pygame.USEREVENT + 2:
                # AI行动
                self.handle_ai_turn()
            
            elif event.type == pygame.USEREVENT + 3:
                # 动画完成后处理
                self.handle_animation_complete()
    
    def handle_click(self, pos):
        """处理点击事件"""
        x, y = pos
        
        # 游戏结束，点击重新开始
        if self.engine.game_state == GameState.GAME_OVER:
            btn_rect = pygame.Rect(WINDOW_WIDTH//2 - 90, WINDOW_HEIGHT//2 + 100,
                                  180, 45)
            if btn_rect.collidepoint(pos):
                self.engine.reset_game()
            return
        
        current_player = self.engine.players[self.engine.current_player_index]
        
        # 点击骰子 - WAITING状态可以再次投掷（6点后）
        dice_rect = pygame.Rect(WINDOW_WIDTH - 120, WINDOW_HEIGHT - 120, 80, 80)
        if dice_rect.collidepoint(pos) and not current_player.is_ai:
            if self.engine.game_state == GameState.WAITING:
                self.engine.roll_dice()
            else:
                # 给玩家提示当前状态
                if self.engine.dice_value > 0:
                    self.engine.message = "请先点击要移动的棋子！"
            return
        
        # 点击棋子（玩家回合，ROLLING状态且已掷骰子）
        if (self.engine.game_state == GameState.ROLLING and 
            not current_player.is_ai and self.engine.dice_value > 0):
            movable = current_player.get_movable_pieces(self.engine.dice_value)
            for piece in current_player.pieces:
                distance = math.hypot(x - piece.x, y - piece.y)
                if distance < 30:  # 棋子点击范围
                    if piece in movable:
                        self.engine.move_piece(piece)
                    else:
                        # 给玩家反馈为什么不能移动
                        if piece.state == PieceState.IN_AIRPORT:
                            self.engine.message = "需要掷出6点才能起飞！"
                        elif piece.state == PieceState.FINISHED:
                            self.engine.message = "这个棋子已经到达终点！"
                    return
    
    def handle_ai_turn(self):
        """处理AI回合"""
        current_player = self.engine.players[self.engine.current_player_index]
        if not current_player.is_ai:
            return
        
        if self.engine.game_state == GameState.WAITING:
            self.engine.roll_dice()
        elif (self.engine.game_state == GameState.ROLLING and 
              self.engine.dice_value > 0):
            movable = current_player.get_movable_pieces(self.engine.dice_value)
            if movable:
                best_piece = AISystem.choose_best_piece(
                    current_player, self.engine.dice_value, self.engine.players)
                if best_piece:
                    self.engine.move_piece(best_piece)
            else:
                # 无可移动棋子，切换下一个玩家
                self.engine.message = f"{current_player.name}无可移动棋子"
                # 检查是否需要继续掷骰子（6点）
                if self.engine.dice_value == 6 and self.engine.consecutive_sixes < 3:
                    self.engine.game_state = GameState.WAITING
                    pygame.time.set_timer(pygame.USEREVENT + 2, 500, 1)
                else:
                    pygame.time.set_timer(pygame.USEREVENT + 1, 800, 1)
    
    def handle_animation_complete(self):
        """处理动画完成"""
        # 更新所有棋子动画
        all_done = True
        for piece in self.engine.animating_pieces:
            if piece.is_animating:
                if piece.update_animation():
                    # 动画完成
                    pass
                else:
                    all_done = False
        
        if not all_done:
            pygame.time.set_timer(pygame.USEREVENT + 3, 50, 1)
            return
        
        # 检查跳跃
        jumped = False
        for piece in self.engine.animating_pieces:
            if self.engine.check_jump(piece):
                jumped = True
        if jumped:
            pygame.time.set_timer(pygame.USEREVENT + 3, 300, 1)
            return
        
        # 检查踩子（包括跳跃后的位置）
        for piece in self.engine.animating_pieces:
            self.engine.check_captures(piece)
        
        # 检查是否需要继续掷骰子（6点规则）
        dice_val = getattr(self.engine, 'just_moved_dice_value', self.engine.dice_value)
        if dice_val == 6 and self.engine.consecutive_sixes < 3:
            self.engine.game_state = GameState.WAITING
            current_player = self.engine.players[self.engine.current_player_index]
            self.engine.dice_value = 0  # 重置骰子值，准备下一次投掷
            if current_player.is_ai:
                pygame.time.set_timer(pygame.USEREVENT + 2, 600, 1)
            else:
                self.engine.message = f"{current_player.name}请再投一次骰子！"
        else:
            # 不是6点，切换玩家
            if self.engine.game_state != GameState.GAME_OVER:
                self.engine.dice_value = 0
                pygame.time.set_timer(pygame.USEREVENT + 1, 800, 1)
    
    def update(self):
        """更新游戏状态"""
        # 更新所有棋子动画
        for player in self.engine.players:
            for piece in player.pieces:
                if piece.is_animating:
                    piece.update_animation()
    
    def render(self):
        """渲染游戏"""
        self.renderer.draw()
        pygame.display.flip()

# ==================== 程序入口 ====================
if __name__ == "__main__":
    try:
        game = AeroplaneChess()
        game.run()
    except Exception as e:
        print(f"程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        input("按回车键退出...")

