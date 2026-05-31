from typing import Dict, Optional

from pydantic import BaseModel, ConfigDict


class CategoryRule(BaseModel):
    """
    分类规则详情
    """
    # 内容类型
    genre_ids: Optional[str] = None
    # 语种
    original_language: Optional[str] = None
    # 国家或地区（电视剧）
    origin_country: Optional[str] = None
    # 国家或地区（电影）
    production_countries: Optional[str] = None
    # 发行年份
    release_year: Optional[str] = None
    # 允许接收其他动态字段
    model_config = ConfigDict(extra='allow')


class CategoryConfig(BaseModel):
    """
    分类策略配置
    """
    # 电影分类策略
    movie: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 电视剧分类策略
    tv: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 动漫分类策略
    anime: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 音乐分类策略
    music: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 短剧分类策略
    short_drama: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 纪录片分类策略
    documentary: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 综艺分类策略
    variety: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 电子书分类策略
    ebook: Optional[Dict[str, Optional[CategoryRule]]] = {}
    # 漫画分类策略
    comic: Optional[Dict[str, Optional[CategoryRule]]] = {}
