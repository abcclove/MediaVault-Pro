# app/db/models/media_metadata.py
# 统一媒体元数据表
#
# 支持五种媒体类型：电影、电视剧、动漫、音乐、短剧
# 使用单表宽表设计，包含所有类型的字段

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()


class MediaMetadata(Base):
    """统一媒体元数据表
    
    设计原则：
    1. 单表存储所有媒体类型
    2. 通用字段 + 类型特定字段（存储在 extra 字段中）
    3. 支持快速查询和统计
    """
    
    __tablename__ = "media_metadata"
    
    # ========== 主键和标识 ==========
    id = Column(Integer, primary_key=True, autoincrement=True)
    media_type = Column(String(20), nullable=False, index=True)  # movie/tv/anime/music/short_drama
    media_id = Column(String(100), unique=True, nullable=False, index=True)  # 唯一标识（格式: type_id）
    
    # ========== 通用字段 ==========
    title = Column(String(500), nullable=False, index=True)  # 标题
    original_title = Column(String(500))  # 原始标题
    plot = Column(Text)  # 剧情简介
    outline = Column(Text)  # 概要
    
    # 评分和热度
    rating = Column(Float)  # 评分（0-10）
    votes = Column(Integer)  # 评分人数
    popularity = Column(Float)  # 热度
    
    # 发行信息
    release_date = Column(String(20))  # 发行日期（YYYY-MM-DD）
    release_year = Column(Integer)  # 发行年份
    
    # 分类
    genres = Column(String(500))  # 流派（逗号分隔）
    country = Column(String(100))  # 国家/地区
    language = Column(String(100))  # 语言
    
    # 时长
    runtime = Column(Integer)  # 时长（分钟）
    
    # 图片
    poster_url = Column(String(500))  # 海报 URL
    backdrop_url = Column(String(500))  # 背景 URL
    
    # ========== 电影/电视剧/动漫通用字段 ==========
    # 演职员
    directors = Column(Text)  # 导演（JSON 数组）
    actors = Column(Text)  # 演员（JSON 数组）
    writers = Column(Text)  # 编剧（JSON 数组）
    
    # 制作公司
    production_companies = Column(Text)  # 制作公司（JSON 数组）
    studio = Column(String(200))  # 工作室
    
    # 分级
    mpaa = Column(String(50))  # MPAA 分级
    certification = Column(String(50))  # 认证
    
    # 状态
    status = Column(String(50))  # 状态（Released/Ended/Ongoing）
    
    # ========== 电视剧/动漫特有字段 ==========
    season = Column(Integer)  # 季号
    episode = Column(Integer)  # 集号
    total_seasons = Column(Integer)  # 总季数
    total_episodes = Column(Integer)  # 总集数
    
    # ========== 动漫特有字段 ==========
    anime_subtype = Column(String(50))  # 动漫子类型（TV/Movie/OVA/SP/Web）
    seiyu_list = Column(Text)  # 声优列表（JSON 数组）
    source_material = Column(String(100))  # 原作（漫画/小说/游戏）
    
    # ========== 音乐特有字段 ==========
    artist = Column(String(200))  # 艺术家
    album_name = Column(String(200))  # 专辑名
    album_artist = Column(String(200))  # 专辑艺术家
    track_number = Column(Integer)  # 曲目编号
    total_tracks = Column(Integer)  # 总曲目数
    composer = Column(String(200))  # 作曲家
    label = Column(String(200))  # 唱片公司
    barcode = Column(String(50))  # 条形码
    isrc = Column(String(50))  # ISRC 码
    
    # ========== 短剧特有字段 ==========
    platform = Column(String(50))  # 平台（douyin/kuaishou/weishi）
    creator = Column(String(200))  # 创作者
    play_count = Column(Integer)  # 播放量
    like_count = Column(Integer)  # 点赞数
    share_count = Column(Integer)  # 分享数
    comment_count = Column(Integer)  # 评论数
    duration = Column(Integer)  # 时长（秒）
    
    # ========== 外部 ID ==========
    tmdb_id = Column(Integer)  # TMDB ID
    bangumi_id = Column(Integer)  # Bangumi ID
    musicbrainz_id = Column(String(100))  # MusicBrainz ID
    audd_id = Column(String(100))  # AudD ID
    
    # ========== 文件信息 ==========
    file_path = Column(String(1000))  # 文件路径
    file_size = Column(Integer)  # 文件大小（字节）
    file_hash = Column(String(64))  # 文件哈希（SHA-256）
    
    # ========== 元数据源 ==========
    metadata_source = Column(String(50))  # 元数据源（tmdb/bangumi/musicbrainz/audd）
    metadata_confidence = Column(Float)  # 元数据置信度（0-1）
    
    # ========== 扩展字段 ==========
    extra = Column(JSON)  # 扩展字段（JSON 格式，存储其他信息）
    
    # ========== 时间戳 ==========
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_scraped_at = Column(DateTime)  # 最后刮削时间
    
    # ========== 索引 ==========
    __table_args__ = (
        # 复合索引
        ("media_type", "release_year"),
        ("media_type", "rating"),
        ("media_type", "popularity"),
        # 单字段索引
        "release_year",
        "rating",
        "popularity",
        "file_path",
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 自动生成 media_id
        if not self.media_id:
            self.media_id = self._generate_media_id()
    
    def _generate_media_id(self) -> str:
        """生成媒体唯一标识"""
        import uuid
        return f"{self.media_type}_{uuid.uuid4().hex[:8]}"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        result = {}
        
        # 基本字段
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            
            # 处理特殊类型
            if isinstance(value, datetime):
                value = value.isoformat()
            elif isinstance(value, dict):
                value = json.dumps(value, ensure_ascii=False)
            
            result[column.name] = value
        
        return result
    
    @classmethod
    def from_dict(cls, data: dict) -> "MediaMetadata":
        """从字典创建实例"""
        # 过滤掉非列字段
        columns = {c.name for c in cls.__table__.columns}
        filtered_data = {k: v for k, v in data.items() if k in columns}
        
        return cls(**filtered_data)
    
    def update_from_dict(self, data: dict) -> None:
        """从字典更新字段"""
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def get_extra_field(self, key: str, default=None):
        """获取扩展字段值"""
        if self.extra and isinstance(self.extra, dict):
            return self.extra.get(key, default)
        return default
    
    def set_extra_field(self, key: str, value) -> None:
        """设置扩展字段值"""
        if self.extra is None:
            self.extra = {}
        elif not isinstance(self.extra, dict):
            self.extra = {}
        
        self.extra[key] = value
    
    def is_movie(self) -> bool:
        """是否为电影"""
        return self.media_type == "movie"
    
    def is_tv(self) -> bool:
        """是否为电视剧"""
        return self.media_type == "tv"
    
    def is_anime(self) -> bool:
        """是否为动漫"""
        return self.media_type == "anime"
    
    def is_music(self) -> bool:
        """是否为音乐"""
        return self.media_type == "music"
    
    def is_short_drama(self) -> bool:
        """是否为短剧"""
        return self.media_type == "short_drama"
    
    def get_display_title(self) -> str:
        """获取显示标题"""
        if self.media_type == "music":
            if self.artist and self.album_name:
                return f"{self.artist} - {self.album_name}"
            elif self.artist:
                return f"{self.artist} - {self.title}"
            else:
                return self.title
        elif self.media_type == "tv" or self.media_type == "anime":
            if self.season and self.episode:
                return f"{self.title} S{self.season:02d}E{self.episode:02d}"
            elif self.season:
                return f"{self.title} S{self.season:02d}"
            else:
                return self.title
        else:
            return self.title
    
    def get_file_info(self) -> dict:
        """获取文件信息"""
        return {
            "path": self.file_path,
            "size": self.file_size,
            "hash": self.file_hash,
        }
    
    def get_metadata_info(self) -> dict:
        """获取元数据信息"""
        return {
            "source": self.metadata_source,
            "confidence": self.metadata_confidence,
            "last_scraped": self.last_scraped_at.isoformat() if self.last_scraped_at else None,
        }
    
    def __repr__(self) -> str:
        return f"<MediaMetadata(id={self.id}, type={self.media_type}, title={self.title[:30]})>"