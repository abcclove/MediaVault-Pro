from enum import Enum
from typing import Optional


# ==================== MediaVault Pro 扩展媒体类型 ====================
class MediaType(Enum):
    MOVIE = "电影"
    TV = "电视剧"
    ANIME = "动漫"
    MUSIC = "音乐"
    SHORT_DRAMA = "短剧"
    DOCUMENTARY = "纪录片"
    VARIETY = "综艺"
    EBOOK = "电子书"
    COMIC = "漫画"
    COLLECTION = "系列"
    UNKNOWN = "未知"

    @staticmethod
    def from_agent(key: str) -> Optional["MediaType"]:
        """转换 agent 键到 MediaType"""
        _map = {
            "movie": MediaType.MOVIE,
            "tv": MediaType.TV,
            "anime": MediaType.ANIME,
            "music": MediaType.MUSIC,
            "short_drama": MediaType.SHORT_DRAMA,
            "documentary": MediaType.DOCUMENTARY,
            "variety": MediaType.VARIETY,
            "ebook": MediaType.EBOOK,
            "comic": MediaType.COMIC,
        }
        return _map.get(key.strip().lower() if key else "")

    def to_agent(self) -> str:
        """MediaType 转为 agent 字符串"""
        return {
            MediaType.MOVIE: "movie",
            MediaType.TV: "tv",
            MediaType.ANIME: "anime",
            MediaType.MUSIC: "music",
            MediaType.SHORT_DRAMA: "short_drama",
            MediaType.DOCUMENTARY: "documentary",
            MediaType.VARIETY: "variety",
            MediaType.EBOOK: "ebook",
            MediaType.COMIC: "comic",
        }.get(self, self.value)


# ==================== 动漫子类型 ====================
class AnimeSubType(Enum):
    TV = "TV"
    MOVIE = "剧场版"
    OVA = "OVA"
    OAD = "OAD"
    SP = "特别篇"
    UNKNOWN = "未知"


# ==================== 短剧平台 ====================
class ShortDramaPlatform(Enum):
    DOUYIN = "抖音"
    KUAISHOU = "快手"
    WEISHI = "微视"
    BILIBILI = "B站"
    YOUTUBE = "YouTube"
    UNKNOWN = "未知"


# ==================== 音乐格式 ====================
class MusicFormat(Enum):
    # 通用格式
    MP3 = "MP3"
    FLAC = "FLAC"
    AAC = "AAC"
    WAV = "WAV"
    ALAC = "ALAC"
    DSD = "DSD"
    OPUS = "Opus"
    # 平台独有加密格式（解密后为 FLAC/MP3 等通用格式）
    KGM = "KGM"          # 酷狗
    KGMA = "KGMA"        # 酷狗高清
    VPR = "VPR"          # 酷狗语音
    NCM = "NCM"          # 网易云音乐
    MGG = "MGG"          # QQ音乐
    MFLAC = "MFLAC"      # QQ音乐无损
    KWM = "KWM"          # 酷我
    QMC0 = "QMC0"        # QQ音乐加密
    QMC3 = "QMC3"        # QQ音乐加密
    QMC4 = "QMC4"        # QQ音乐加密
    QMCFLAC = "QMCFLAC"  # QQ音乐FLAC加密
    QMCOGG = "QMCOGG"    # QQ音乐OGG加密
    XM = "XM"            # 喜马拉雅
    UNKNOWN = "未知"


def media_type_to_agent(value) -> Optional[str]:
    """将 MediaType 枚举或中文字符串统一转为 agent 字符串"""
    if isinstance(value, MediaType):
        return value.to_agent()
    if isinstance(value, str):
        mt = MediaType.from_agent(value)
        return mt.to_agent() if mt else value
    return None


# ==================== 排序类型 ====================
class SortType(Enum):
    TIME = "time"
    COUNT = "count"
    RATING = "rating"


# ==================== 种子状态 ====================
class TorrentStatus(Enum):
    TRANSFER = "可转移"
    DOWNLOADING = "下载中"


# ==================== 异步广播事件 ====================
class EventType(Enum):
    PluginReload = "plugin.reload"
    PluginAction = "plugin.action"
    PluginTriggered = "plugin.triggered"
    CommandExcute = "command.excute"
    SiteDeleted = "site.deleted"
    SiteUpdated = "site.updated"
    SiteRefreshed = "site.refreshed"
    TransferComplete = "transfer.complete"
    TransferFailed = "transfer.failed"
    SubtitleTransferComplete = "transfer.subtitle.complete"
    SubtitleTransferFailed = "transfer.subtitle.failed"
    AudioTransferComplete = "transfer.audio.complete"
    AudioTransferFailed = "transfer.audio.failed"
    DownloadAdded = "download.added"
    HistoryDeleted = "history.deleted"
    DownloadFileDeleted = "downloadfile.deleted"
    DownloadDeleted = "download.deleted"
    UserMessage = "user.message"
    WebhookMessage = "webhook.message"
    NoticeMessage = "notice.message"
    SubscribeAdded = "subscribe.added"
    SubscribeModified = "subscribe.modified"
    SubscribeDeleted = "subscribe.deleted"
    SubscribeComplete = "subscribe.complete"
    SystemError = "system.error"
    MetadataScrape = "metadata.scrape"
    ModuleReload = "module.reload"
    ConfigChanged = "config.updated"
    MessageAction = "message.action"
    WorkflowExecute = "workflow.execute"
    AgentTokensUsage = "agent.tokens.usage"


# EventType中文名称翻译字典
EVENT_TYPE_NAMES = {
    EventType.PluginReload: "插件重载",
    EventType.PluginAction: "触发插件动作",
    EventType.PluginTriggered: "触发插件事件",
    EventType.CommandExcute: "执行命令",
    EventType.SiteDeleted: "站点已删除",
    EventType.SiteUpdated: "站点已更新",
    EventType.SiteRefreshed: "站点已刷新",
    EventType.TransferComplete: "整理完成",
    EventType.TransferFailed: "整理失败",
    EventType.SubtitleTransferComplete: "字幕整理完成",
    EventType.SubtitleTransferFailed: "字幕整理失败",
    EventType.AudioTransferComplete: "音频整理完成",
    EventType.AudioTransferFailed: "音频整理失败",
    EventType.DownloadAdded: "添加下载",
    EventType.HistoryDeleted: "删除历史记录",
    EventType.DownloadFileDeleted: "删除下载源文件",
    EventType.DownloadDeleted: "删除下载任务",
    EventType.UserMessage: "收到用户消息",
    EventType.WebhookMessage: "收到Webhook消息",
    EventType.NoticeMessage: "发送消息通知",
    EventType.SubscribeAdded: "添加订阅",
    EventType.SubscribeModified: "订阅已调整",
    EventType.SubscribeDeleted: "订阅已删除",
    EventType.SubscribeComplete: "订阅已完成",
    EventType.SystemError: "系统错误",
    EventType.MetadataScrape: "刮削元数据",
    EventType.ModuleReload: "模块重载",
    EventType.ConfigChanged: "配置项更新",
    EventType.MessageAction: "消息交互动作",
    EventType.WorkflowExecute: "执行工作流",
    EventType.AgentTokensUsage: "Agent Tokens 用量",
}


# ==================== 同步链式事件 ====================
class ChainEventType(Enum):
    NameRecognize = "name.recognize"
    AuthVerification = "auth.verification"
    AuthIntercept = "auth.intercept"
    CommandRegister = "command.register"
    TransferRename = "transfer.rename"
    TransferRenameBuild = "transfer.rename.build"
    TransferIntercept = "transfer.intercept"
    TransferOverwriteCheck = "transfer.overwrite.check"
    ResourceSelection = "resource.selection"
    ResourceDownload = "resource.download"
    DiscoverSource = "discover.source"
    MediaRecognizeConvert = "media.recognize.convert"
    RecommendSource = "recommend.source"
    WorkflowExecution = "workflow.execution"
    StorageOperSelection = "storage.operation"
    AgentLLMProvider = "agent.llm.provider"


# ==================== 系统配置 Key ====================
class SystemConfigKey(Enum):
    Downloaders = "Downloaders"
    MediaServers = "MediaServers"
    Notifications = "Notifications"
    NotificationSwitchs = "NotificationSwitchs"
    Directories = "Directories"
    Storages = "Storages"
    IndexerSites = "IndexerSites"
    RssSites = "RssSites"
    CustomReleaseGroups = "CustomReleaseGroups"
    Customization = "Customization"
    CustomIdentifiers = "CustomIdentifiers"
    EpisodeFormatRuleTable = "EpisodeFormatRuleTable"
    TransferExcludeWords = "TransferExcludeWords"
    TorrentsPriority = "TorrentsPriority"
    CustomFilterRules = "CustomFilterRules"
    UserFilterRuleGroups = "UserFilterRuleGroups"
    SearchFilterRuleGroups = "SearchFilterRuleGroups"
    SubscribeFilterRuleGroups = "SubscribeFilterRuleGroups"
    SubscribeDefaultParams = "SubscribeDefaultParams"
    BestVersionFilterRuleGroups = "BestVersionFilterRuleGroups"
    SubscribeReport = "SubscribeReport"
    UserCustomCSS = "UserCustomCSS"
    UserInstalledPlugins = "UserInstalledPlugins"
    PluginFolders = "PluginFolders"
    DefaultMovieSubscribeConfig = "DefaultMovieSubscribeConfig"
    DefaultTvSubscribeConfig = "DefaultTvSubscribeConfig"
    UserSiteAuthParams = "UserSiteAuthParams"
    FollowSubscribers = "FollowSubscribers"
    NotificationSendTime = "NotificationSendTime"
    AIAgentConfig = "AIAgentConfig"
    NotificationTemplates = "NotificationTemplates"
    ScrapingSwitchs = "ScrapingSwitchs"
    PluginInstallReport = "PluginInstallReport"
    SetupWizardState = "SetupWizardState"
    UgreenSessionCache = "UgreenSessionCache"


# ==================== 用户配置 Key ====================
class UserConfigKey(Enum):
    Dashboard = "Dashboard"


# ==================== 处理进度 Key ====================
class ProgressKey(Enum):
    Search = "search"
    FileTransfer = "filetransfer"
    BatchRename = "batchrename"


# ==================== 媒体图片类型 ====================
class MediaImageType(Enum):
    Poster = "poster_path"
    Backdrop = "backdrop_path"


# ==================== 消息类型 ====================
class ContentType(Enum):
    MOVIE = "电影"
    TV = "电视剧"
    ANIME = "动漫"
    MUSIC = "音乐"
    SHORT_DRAMA = "短剧"
    DOCUMENTARY = "纪录片"
    VARIETY = "综艺"
    EBOOK = "电子书"
    COMIC = "漫画"
    COLLECTION = "系列"
    UNKNOWN = "未知"


class NotificationType(Enum):
    Download = "资源下载"
    Organize = "整理入库"
    Subscribe = "订阅"
    SiteMessage = "站点"
    MediaServer = "媒体服务器"
    Manual = "手动处理"
    Plugin = "插件"
    Agent = "智能体"
    Other = "其它"


# ==================== 消息渠道 ====================
class MessageChannel(Enum):
    Wechat = "微信"
    Feishu = "飞书"
    WechatClawBot = "微信ClawBot"
    Telegram = "Telegram"
    Slack = "Slack"
    Discord = "Discord"
    SynologyChat = "SynologyChat"
    VoceChat = "VoceChat"
    Web = "Web"
    WebPush = "WebPush"
    QQ = "QQ"
    Email = "Email"
    OneBot11 = "OneBot-11"


# ==================== 下载器类型 ====================
class DownloaderType(Enum):
    Qbittorrent = "Qbittorrent"
    Transmission = "Transmission"
    Rtorrent = "Rtorrent"


# ==================== 媒体服务器类型 ====================
class MediaServerType(Enum):
    Emby = "Emby"
    ZSpace = "ZSpace"
    Jellyfin = "Jellyfin"
    Plex = "Plex"
    TrimeMedia = "TrimeMedia"
    Ugreen = "Ugreen"


# ==================== 识别器类型 ====================
class MediaRecognizeType(Enum):
    Douban = "豆瓣"
    TMDB = "TheMovieDb"
    TVDB = "TheTvDb"
    Bangumi = "Bangumi"


# ==================== 存储类型 ====================
class StorageSchema(Enum):
    Local = "local"
    Alipan = "alipan"
    U115 = "u115"
    Rclone = "rclone"
    Alist = "alist"
    SMB = "smb"


# ==================== 模块类型 ====================
class ModuleType(Enum):
    Downloader = "downloader"
    MediaServer = "mediaserver"
    Notification = "notification"
    MediaRecognize = "mediarecognize"
    Indexer = "indexer"
    Music = "music"
    Anime = "anime"
    ShortDrama = "shortdrama"
    Other = "other"


# ==================== 其他杂项模块类型 ====================
class OtherModulesType(Enum):
    Subtitle = "站点字幕"
    Fanart = "Fanart"
    FileManager = "文件整理"
    Filter = "过滤器"
    Indexer = "站点索引"
    PostgreSQL = "PostgreSQL"
    Redis = "Redis"
    Music = "音乐"
    Anime = "动漫"
    ShortDrama = "短剧"


class NameValueEnum(Enum):
    """支持名称和值双重匹配的枚举基类"""

    @classmethod
    def from_name(cls, name: str) -> Optional["NameValueEnum"]:
        for member in cls:
            if member.name.lower() == name.lower() or member.value == name:
                return member
        return None


# 刮削策略
class ScrapingPolicy(NameValueEnum):
    MISSINGONLY = "仅缺失"
    SKIP = "跳过"
    OVERWRITE = "覆盖"


# 刮削目标类型
class ScrapingTarget(NameValueEnum):
    MOVIE = "电影"
    TV = "电视剧"
    SEASON = "季"
    EPISODE = "集"


# 刮削元数据类型
class ScrapingMetadata(NameValueEnum):
    NFO = "NFO"
    POSTER = "海报"
    BACKDROP = "背景图"
    LOGO = "Logo"
    BANNER = "横幅图"
    THUMB = "缩略图"
    DISC = "光盘图"
    CLEARART = "透明艺术图"
    LANDSCAPE = "横版缩略图"