"""
八字排盘服务

提供八字排盘、分析功能
基于传统命理学理论，参考《滴天髓》《子平真诠》等经典
"""
from datetime import datetime, date
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import math
import uuid

# ==================== 基础数据 ====================

# 天干
TIAN_GAN = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸']

# 地支
DI_ZHI = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']

# 天干五行
TIAN_GAN_WUXING = {
    '甲': '木', '乙': '木', '丙': '火', '丁': '火', '戊': '土',
    '己': '土', '庚': '金', '辛': '金', '壬': '水', '癸': '水'
}

# 地支五行
DI_ZHI_WUXING = {
    '子': '水', '丑': '土', '寅': '木', '卯': '木', '辰': '土', '巳': '火',
    '午': '火', '未': '土', '申': '金', '酉': '金', '戌': '土', '亥': '水'
}

# 天干阴阳
TIAN_GAN_YINYANG = {
    '甲': '阳', '乙': '阴', '丙': '阳', '丁': '阴', '戊': '阳',
    '己': '阴', '庚': '阳', '辛': '阴', '壬': '阳', '癸': '阴'
}

# 地支阴阳
DI_ZHI_YINYANG = {
    '子': '阳', '丑': '阴', '寅': '阳', '卯': '阴', '辰': '阳', '巳': '阴',
    '午': '阳', '未': '阴', '申': '阳', '酉': '阴', '戌': '阳', '亥': '阴'
}

# 纳音
NAYIN = {
    ('甲子', '乙丑'): '海中金', ('丙寅', '丁卯'): '炉中火', ('戊辰', '己巳'): '大林木',
    ('庚午', '辛未'): '路旁土', ('壬申', '癸酉'): '剑锋金', ('甲戌', '乙亥'): '山头火',
    ('丙子', '丁丑'): '涧下水', ('戊寅', '己卯'): '城头土', ('庚辰', '辛巳'): '白蜡金',
    ('壬午', '癸未'): '杨柳木', ('甲申', '乙酉'): '泉中水', ('丙戌', '丁亥'): '屋上土',
    ('戊子', '己丑'): '霹雳火', ('庚寅', '辛卯'): '松柏木', ('壬辰', '癸巳'): '长流水',
    ('甲午', '乙未'): '沙中金', ('丙申', '丁酉'): '山下火', ('戊戌', '己亥'): '平地木',
    ('庚子', '辛丑'): '壁上土', ('壬寅', '癸卯'): '金箔金', ('甲辰', '乙巳'): '覆灯火',
    ('丙午', '丁未'): '天河水', ('戊申', '己酉'): '大驿土', ('庚戌', '辛亥'): '钗钏金',
    ('壬子', '癸丑'): '桑柘木', ('甲寅', '乙卯'): '大溪水', ('丙辰', '丁巳'): '沙中土',
    ('戊午', '己未'): '天上火', ('庚申', '辛酉'): '石榴木', ('壬戌', '癸亥'): '大海水',
}

# 十神
SHISHEN_NAMES = ['比肩', '劫财', '食神', '伤官', '正财', '偏财', '正官', '七杀', '正印', '偏印']

# 地支藏干
CANG_GAN = {
    '子': ['癸'],
    '丑': ['己', '癸', '辛'],
    '寅': ['甲', '丙', '戊'],
    '卯': ['乙'],
    '辰': ['戊', '乙', '癸'],
    '巳': ['丙', '戊', '庚'],
    '午': ['丁', '己'],
    '未': ['己', '丁', '乙'],
    '申': ['庚', '壬', '戊'],
    '酉': ['辛'],
    '戌': ['戊', '辛', '丁'],
    '亥': ['壬', '甲'],
}

# 神煞数据
SHENSHA_RULES = {
    '天乙贵人': {
        'rule': 'day_master',
        '甲戊庚': ['丑', '未'],
        '乙己': ['子', '申'],
        '丙丁': ['亥', '酉'],
        '壬癸': ['卯', '巳'],
        '辛': ['午', '寅'],
    },
    '文昌': {
        'rule': 'day_master',
        '甲': '巳', '乙': '午', '丙': '申', '丁': '酉', '戊': '申',
        '己': '酉', '庚': '亥', '辛': '子', '壬': '寅', '癸': '卯',
    },
    '桃花': {
        'rule': 'year_branch',
        '寅午戌': '卯', '申子辰': '酉', '巳酉丑': '午', '亥卯未': '子',
    },
}


@dataclass
class FourPillars:
    """四柱数据"""
    year: Dict[str, Any]
    month: Dict[str, Any]
    day: Dict[str, Any]
    hour: Dict[str, Any]


class BaziService:
    """八字排盘服务"""

    def __init__(self):
        self.chart_id = None

    def create_chart(
        self,
        gender: str,
        birth_year: int,
        birth_month: int,
        birth_day: int,
        birth_hour: int,
        birth_minute: int = 0,
        birth_type: str = 'solar',
        name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        创建八字命盘

        Args:
            gender: 性别 male/female
            birth_year: 出生年
            birth_month: 出生月
            birth_day: 出生日
            birth_hour: 出生时（0-23）
            birth_minute: 出生分（0-59）
            birth_type: 历法类型 solar/lunar
            name: 姓名（可选）

        Returns:
            完整的八字命盘数据
        """
        self.chart_id = str(uuid.uuid4())

        # 处理农历日期（简化处理，实际应使用历法库）
        if birth_type == 'lunar':
            # TODO: 使用 lunarcalendar 或 cnlunar 进行农历转公历
            birth_date = self._lunar_to_solar(birth_year, birth_month, birth_day)
        else:
            birth_date = date(birth_year, birth_month, birth_day)

        # 计算四柱
        four_pillars = self._calculate_four_pillars(birth_date, birth_hour)

        # 计算五行统计
        five_elements = self._calculate_five_elements(four_pillars)

        # 计算十神
        ten_gods = self._calculate_ten_gods(four_pillars)

        # 计算神煞
        shensha = self._calculate_shensha(four_pillars)

        # 计算大运
        dayun = self._calculate_dayun(four_pillars, gender)

        # 计算流年
        liunian = self._calculate_liunian()

        # 构建返回数据
        result = {
            'chart_id': self.chart_id,
            'basic_info': {
                'name': name,
                'gender': gender,
                'birth_time': f"{birth_year}年{birth_month}月{birth_day}日 {birth_hour}:{birth_minute:02d}",
                'lunar_time': self._get_lunar_time(birth_date),
            },
            'four_pillars': four_pillars,
            'five_elements': five_elements,
            'ten_gods': ten_gods,
            'shensha': shensha,
            'dayun': dayun,
            'liunian': liunian,
        }

        return result

    def _calculate_four_pillars(self, birth_date: date, birth_hour: int) -> Dict[str, Any]:
        """计算四柱八字"""
        # 年柱
        year_pillar = self._get_year_pillar(birth_date.year)

        # 月柱
        month_pillar = self._get_month_pillar(birth_date.year, birth_date.month)

        # 日柱
        day_pillar = self._get_day_pillar(birth_date)

        # 时柱
        hour_pillar = self._get_hour_pillar(day_pillar['stem'], birth_hour)

        return {
            'year': year_pillar,
            'month': month_pillar,
            'day': day_pillar,
            'hour': hour_pillar,
        }

    def _get_year_pillar(self, year: int) -> Dict[str, Any]:
        """获取年柱"""
        # 以立春为界，这里简化处理
        gan_index = (year - 4) % 10
        zhi_index = (year - 4) % 12

        stem = TIAN_GAN[gan_index]
        branch = DI_ZHI[zhi_index]

        return {
            'stem': stem,
            'branch': branch,
            'nayin': self._get_nayin(stem, branch),
            'wuxing': TIAN_GAN_WUXING[stem],
        }

    def _get_month_pillar(self, year: int, month: int) -> Dict[str, Any]:
        """获取月柱"""
        # 年干决定月干起点
        year_gan_index = (year - 4) % 10
        # 月干 = (年干 * 2 + 月支序号) % 10
        month_gan_index = (year_gan_index * 2 + month) % 10

        # 月支（以节气为界，简化处理）
        month_zhi_index = (month + 1) % 12

        stem = TIAN_GAN[month_gan_index]
        branch = DI_ZHI[month_zhi_index]

        return {
            'stem': stem,
            'branch': branch,
            'nayin': self._get_nayin(stem, branch),
            'wuxing': TIAN_GAN_WUXING[stem],
        }

    def _get_day_pillar(self, birth_date: date) -> Dict[str, Any]:
        """获取日柱"""
        # 使用基点计算日干支
        # 基点: 1900年1月1日 为 甲戌日
        base_date = date(1900, 1, 1)
        delta = (birth_date - base_date).days

        gan_index = delta % 10
        zhi_index = delta % 12

        stem = TIAN_GAN[gan_index]
        branch = DI_ZHI[zhi_index]

        return {
            'stem': stem,
            'branch': branch,
            'nayin': self._get_nayin(stem, branch),
            'wuxing': TIAN_GAN_WUXING[stem],
            'is_day_master': True,
        }

    def _get_hour_pillar(self, day_stem: str, hour: int) -> Dict[str, Any]:
        """获取时柱"""
        # 时辰对应
        hour_zhi_map = {
            23: '子', 0: '子',
            1: '丑', 2: '丑',
            3: '寅', 4: '寅',
            5: '卯', 6: '卯',
            7: '辰', 8: '辰',
            9: '巳', 10: '巳',
            11: '午', 12: '午',
            13: '未', 14: '未',
            15: '申', 16: '申',
            17: '酉', 18: '酉',
            19: '戌', 20: '戌',
            21: '亥', 22: '亥',
        }

        branch = hour_zhi_map.get(hour, '子')

        # 时干 = (日干序号 * 2 + 时支序号) % 10
        day_gan_index = TIAN_GAN.index(day_stem)
        hour_zhi_index = DI_ZHI.index(branch)
        hour_gan_index = (day_gan_index * 2 + hour_zhi_index) % 10

        stem = TIAN_GAN[hour_gan_index]

        return {
            'stem': stem,
            'branch': branch,
            'nayin': self._get_nayin(stem, branch),
            'wuxing': TIAN_GAN_WUXING[stem],
        }

    def _get_nayin(self, stem: str, branch: str) -> str:
        """获取纳音"""
        gan_zhi = stem + branch
        for (g1, g2), nayin in NAYIN.items():
            if gan_zhi == g1 or gan_zhi == g2:
                return nayin
        return ''

    def _calculate_five_elements(self, four_pillars: Dict) -> Dict[str, int]:
        """计算五行统计"""
        elements = {'金': 0, '木': 0, '水': 0, '火': 0, '土': 0}

        for pillar_name, pillar in four_pillars.items():
            # 统计天干五行
            stem_wuxing = TIAN_GAN_WUXING[pillar['stem']]
            elements[stem_wuxing] += 1

            # 统计地支五行
            branch_wuxing = DI_ZHI_WUXING[pillar['branch']]
            elements[branch_wuxing] += 1

        return elements

    def _calculate_ten_gods(self, four_pillars: Dict) -> Dict[str, Any]:
        """计算十神"""
        day_stem = four_pillars['day']['stem']
        day_wuxing = TIAN_GAN_WUXING[day_stem]
        day_yinyang = TIAN_GAN_YINYANG[day_stem]

        ten_gods = {}

        for pillar_name, pillar in four_pillars.items():
            if pillar_name == 'day':
                ten_gods[pillar_name] = '日主'
                continue

            stem = pillar['stem']
            stem_wuxing = TIAN_GAN_WUXING[stem]
            stem_yinyang = TIAN_GAN_YINYANG[stem]

            ten_god = self._get_ten_god(day_wuxing, day_yinyang, stem_wuxing, stem_yinyang)
            ten_gods[pillar_name] = ten_god

        return ten_gods

    def _get_ten_god(self, day_wuxing: str, day_yinyang: str,
                     target_wuxing: str, target_yinyang: str) -> str:
        """根据日主五行和目标五行计算十神"""
        # 五行相生相克关系
        wuxing_order = ['木', '火', '土', '金', '水']

        day_index = wuxing_order.index(day_wuxing)
        target_index = wuxing_order.index(target_wuxing)

        # 计算关系
        diff = (target_index - day_index) % 5

        same_yinyang = day_yinyang == target_yinyang

        if diff == 0:  # 同五行
            return '比肩' if same_yinyang else '劫财'
        elif diff == 1:  # 我生
            return '食神' if same_yinyang else '伤官'
        elif diff == 2:  # 我克
            return '偏财' if same_yinyang else '正财'
        elif diff == 3:  # 克我
            return '七杀' if same_yinyang else '正官'
        else:  # diff == 4, 生我
            return '偏印' if same_yinyang else '正印'

    def _calculate_shensha(self, four_pillars: Dict) -> List[Dict[str, str]]:
        """计算神煞"""
        shensha_list = []

        day_stem = four_pillars['day']['stem']
        year_branch = four_pillars['year']['branch']
        all_branches = [p['branch'] for p in four_pillars.values()]

        # 天乙贵人
        tianyi = SHENSHA_RULES['天乙贵人']
        for key, branches in tianyi.items():
            if key != 'rule' and day_stem in key:
                for b in branches:
                    if b in all_branches:
                        position = [k for k, v in four_pillars.items() if v['branch'] == b][0]
                        shensha_list.append({'name': '天乙贵人', 'position': f'{position}支'})

        # 文昌
        wenchang = SHENSHA_RULES['文昌']
        if day_stem in wenchang:
            target_branch = wenchang[day_stem]
            if target_branch in all_branches:
                position = [k for k, v in four_pillars.items() if v['branch'] == target_branch][0]
                shensha_list.append({'name': '文昌', 'position': f'{position}支'})

        # 桃花
        taohua = SHENSHA_RULES['桃花']
        for key, branch in taohua.items():
            if key != 'rule' and year_branch in key:
                if branch in all_branches:
                    position = [k for k, v in four_pillars.items() if v['branch'] == branch][0]
                    shensha_list.append({'name': '桃花', 'position': f'{position}支'})

        return shensha_list

    def _calculate_dayun(self, four_pillars: Dict, gender: str) -> List[Dict[str, Any]]:
        """计算大运"""
        dayun_list = []

        # 简化计算：基于月柱顺逆
        month_stem = four_pillars['month']['stem']
        month_branch = four_pillars['month']['branch']

        # 阳男阴女顺行，阴男阳女逆行
        day_stem = four_pillars['day']['stem']
        is_yang = TIAN_GAN_YINYANG[day_stem] == '阳'
        is_male = gender == 'male'

        forward = (is_yang and is_male) or (not is_yang and not is_male)

        stem_index = TIAN_GAN.index(month_stem)
        branch_index = DI_ZHI.index(month_branch)

        for i in range(1, 9):  # 8步大运
            if forward:
                stem_index = (stem_index + 1) % 10
                branch_index = (branch_index + 1) % 12
            else:
                stem_index = (stem_index - 1) % 10
                branch_index = (branch_index - 1) % 12

            start_age = i * 10 - 5  # 起运年龄（简化计算）

            dayun_list.append({
                'order': i,
                'stem': TIAN_GAN[stem_index],
                'branch': DI_ZHI[branch_index],
                'age_range': f'{start_age}-{start_age + 9}',
            })

        return dayun_list

    def _calculate_liunian(self, start_year: int = 2024, count: int = 10) -> Dict[str, Dict[str, str]]:
        """计算流年"""
        liunian = {}

        for i in range(count):
            year = start_year + i
            gan_index = (year - 4) % 10
            zhi_index = (year - 4) % 12

            liunian[str(year)] = {
                'stem': TIAN_GAN[gan_index],
                'branch': DI_ZHI[zhi_index],
            }

        return liunian

    def _lunar_to_solar(self, year: int, month: int, day: int) -> date:
        """农历转公历（简化实现）"""
        # TODO: 集成 lunarcalendar 或 cnlunar 库
        # 这里返回近似值
        return date(year, month, day)

    def _get_lunar_time(self, solar_date: date) -> str:
        """获取农历时间（简化实现）"""
        # TODO: 集成历法库
        return f"农历{ solar_date.month}月{solar_date.day}日"

    def analyze_chart(self, chart_id: str, analysis_type: str = 'full') -> Dict[str, Any]:
        """
        分析八字命盘

        Args:
            chart_id: 命盘ID
            analysis_type: 分析类型 full/basic/career/marriage

        Returns:
            分析结果
        """
        # TODO: 实现深度分析，结合RAG知识库
        # 这里返回基础分析框架
        return {
            'chart_id': chart_id,
            'analysis': {
                'day_master': {
                    'element': '待分析',
                    'strength': '待分析',
                    'score': 0,
                    'explanation': '需要完整的命盘数据进行深度分析',
                },
                'geju': {
                    'type': '待分析',
                    'explanation': '需要根据月令藏干判断格局',
                },
                'yongshen': {
                    'yong': '待定',
                    'xi': '待定',
                    'ji': '待定',
                    'explanation': '需要根据日主强弱和格局确定用神',
                },
                'personality': '待分析',
                'career': '待分析',
                'marriage': '待分析',
                'health': '待分析',
            },
            'sources': [
                {'book': '滴天髓', 'reference': '论格局'},
                {'book': '子平真诠', 'reference': '论用神'},
            ],
            'note': '深度分析功能开发中，将结合知识库提供专业解读',
        }


# 服务实例
bazi_service = BaziService()


def get_bazi_service() -> BaziService:
    """获取八字服务实例"""
    return bazi_service
