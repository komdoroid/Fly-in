"""ターミナル出力の色付け。"""


class ColorFormatter:
    """ゾーンの色名をANSIエスケープシーケンスに変換するクラス"""
    _CODES: dict[str, str] = {
        # 基本8色
        'black': '90', 'red': '31', 'green': '32', 'yellow': '33',
        'blue': '34', 'magenta': '35', 'cyan': '36', 'white': '37',
        # 256色拡張 (38;5;n)
        'orange': '38;5;214', 'gold': '38;5;220', 'brown': '38;5;130',
        'darkred': '38;5;88', 'maroon': '38;5;89', 'crimson': '38;5;161',
        'purple': '38;5;90', 'violet': '38;5;213', 'lime': '38;5;46',
        }

    _RESET: str = '\033[0m'

    def paint(self, text: str, color: str | None) -> str:
        """文字列に色を付ける。

        Args:
            text(str): 色を付ける文字列
            color(str | None): 色名。大文字と小文字は区別しない

        Returns:
            str: 色を付けた文字列。色の指定がない場合や未対応の色なら元の文字列。
        """
        if color is None:
            return text
        code = self._CODES.get(color.lower())
        if code is None:
            return text
        return f'\033[{code}m{text}{self._RESET}'
