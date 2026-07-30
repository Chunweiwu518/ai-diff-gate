# ai-diff-gate

在 commit 之前，擋下 AI 產出的程式碼最常見的那幾種地雷。

只看這次變更「新增的行」，不掃整個專案，所以不會拿舊債來煩你。零第三方依賴，Python 3.11 以上就能跑。

```
$ ai-diff-gate
src/api/orders.py:3  ERROR  hardcoded-secret
    'API_KEY' 被寫成字面值
    修法：移到環境變數或 .env（並確認 .env 在 .gitignore 裡）；若已經 commit 過就要作廢重發
src/api/orders.py:6  WARN   untested-function
    新增 create_order() 但這次變更沒有測試提到它
    修法：先寫一個會失敗的測試，看到它紅，再讓實作把它變綠
src/api/orders.py:8  WARN   leftover-debug
    print 除錯輸出
    修法：改用 logging，print 在服務裡不會進 log 系統
src/api/orders.py:16  ERROR  silent-except
    例外被吞掉，呼叫端無法分辨成功與失敗
    修法：改成 logger.warning(f"...: {e}") 或讓例外往上拋，不要吞掉

共 4 項（error 2、warn 2）
```

上面是實際輸出，對應的是一個很典型的 AI 產物：一支把 API key 寫死、用 `print` 除錯、最後 `except Exception: pass` 收尾的下單函式。

## 為什麼會有這個工具

用 Claude Code、Cursor、Copilot 寫東西的速度確實快，但它們產出的程式碼有幾種很固定的失敗模式，而且都是「跑起來沒事、出事的時候查不到」那種：

- `except Exception: pass`。模型很喜歡加保護，於是把錯誤吞掉。之後那條路徑壞掉，沒有人會知道。
- 為了讓範例能跑，把 API key、密碼直接寫在原始碼裡，然後就這樣被 commit 進去。
- 新函式寫得又快又漂亮，但沒有任何測試碰過它。
- `print`、`console.log`、`breakpoint()`、`TODO` 留在檔案裡跟著上線。

這些東西 code review 抓得到，但人的注意力有限，而且產出速度變快之後，review 的量也跟著變大。這個工具就是把「每次都要看一遍」的部分交給機器，讓 review 的注意力留給真正需要判斷的地方。

它不是要取代 linter。ruff、eslint、bandit 各有各的守備範圍；這裡只針對「AI 寫的東西容易長成什麼樣」這件事。

## 安裝

還沒上 PyPI，先從 GitHub 裝：

```bash
pip install git+https://github.com/Chunweiwu518/ai-diff-gate.git
```

或 clone 下來裝成可編輯模式：

```bash
git clone https://github.com/Chunweiwu518/ai-diff-gate.git
cd ai-diff-gate
pip install -e ".[dev]"
pytest
```

## 用法

檢查已經 staged 的變更，也就是 `git commit` 即將記錄的內容：

```bash
ai-diff-gate
```

當成 pre-commit hook（`.git/hooks/pre-commit`）：

```bash
#!/bin/sh
ai-diff-gate || exit 1
```

搭配 [pre-commit](https://pre-commit.com) 框架，在 `.pre-commit-config.yaml` 裡寫：

```yaml
repos:
  - repo: https://github.com/Chunweiwu518/ai-diff-gate
    rev: v0.1.0
    hooks:
      - id: ai-diff-gate
```

在 CI 檢查整個 pull request：

```bash
git fetch origin main --depth=1
ai-diff-gate --rev origin/main...HEAD --format github
```

`--format github` 會輸出 GitHub Actions 的 workflow command，findings 會直接標在 pull request 的 diff 上。

其他選項：

| 選項 | 作用 |
|---|---|
| `--rev REV` | 檢查一個 revision range，例如 `origin/main...HEAD` |
| `--files PATH...` | 把整個檔案當成新增內容來檢查，適合一次性盤點 |
| `--format text\|json\|github` | 輸出格式，預設 `text` |
| `--strict` | 讓 warn 也造成失敗 |
| `--no-color` | 不輸出顏色 |

離開碼：`0` 沒有阻擋項，`1` 有 error（加了 `--strict` 時 warn 也算），`2` 執行環境有問題（例如不在 git repository 裡）。

## 規則

| 規則 | 預設 | 抓什麼 |
|---|---|---|
| `silent-except` | error | `except ...: pass`、`except ...: ...`，以及 JS/TS 的空 `catch {}`。Python 用 AST 判斷，所以縮排與註解不影響結果 |
| `hardcoded-secret` | error | 看起來像密鑰的變數被指派字面字串，或出現 AWS access key id、GitHub token、OpenAI 樣式 key、私鑰標頭等只會屬於真憑證的形狀 |
| `no-verify` | error | 被 commit 進檔案的「跳過檢查」指令：`git commit` 的 hook 跳過旗標、簽章跳過旗標、pre-commit 的 `SKIP=` 環境變數 |
| `leftover-debug` | warn | `breakpoint()`、`pdb.set_trace()`、`debugger`、`console.log`、服務程式碼裡的 `print`、`TODO`／`FIXME`／`XXX`／`HACK` |
| `untested-function` | warn | 新增的公開函式，名字沒有出現在這次變更的任何測試檔裡 |

幾個刻意的設計：

- **只看新增的行。** 舊的 `except: pass` 不是這次 commit 的責任，硬要一起修只會讓人關掉整個工具。
- **`hardcoded-secret` 會放過明顯的佔位字串**（`your-key-here`、`<replace-me>`、`${SECRET}`、`xxxxxxxx`）以及從環境變數讀取的寫法。
- **`leftover-debug` 允許 CLI 類檔案使用 `print`**（`cli.py`、`__main__.py`、`manage.py` 等），因為那本來就是它們的輸出方式；文件檔（`.md`、`.rst`、`.txt`、`.adoc`）整個跳過，文件引用這些字是本分。
- **`untested-function` 不量測覆蓋率、也不執行測試。** 它只問「這次有沒有任何測試提到這個名字」，這是最便宜的近似值，而且不需要能跑起你的測試環境。私有函式（開頭底線）不管。

## 豁免

有時候那行就是刻意的，或那個檔案本身就是規則的測試素材。

行內豁免，只影響那一行：

```python
API_KEY = "not-a-real-key-just-a-fixture"  # ai-diff-gate: ignore[hardcoded-secret]
value = compute()  # ai-diff-gate: ignore
```

檔案層級豁免，寫在檔案開頭 20 行內：

```python
# ai-diff-gate: ignore-file[hardcoded-secret] 本檔存放刻意寫死的假金鑰，作為規則的測試素材
```

兩者都支援 `#` 與 `//` 註解，`[...]` 裡可以用逗號列多個規則，不寫 `[...]` 就是關掉整行或整檔的所有規則。

建議寫豁免的時候順手加一句原因。半年後看到一個沒有理由的豁免，沒人敢動它。

## 設定

放在 `pyproject.toml`，全部欄位都可以省略：

```toml
[tool.ai_diff_gate]
exclude = ["migrations/", "vendor/"]

[tool.ai_diff_gate.rules]
untested-function = "error"   # 提高嚴重度
leftover-debug = "off"        # 關掉
```

每條規則可以設成 `error`、`warn` 或 `off`。`exclude` 是路徑的子字串比對，預設已經包含 `.venv/`、`node_modules/`、`dist/`、`build/`、`migrations/`、`__pycache__/`。

## 它不做什麼

講清楚比較好，免得你期待錯：

- 不做型別檢查、不做風格檢查、不排 import。那是 ruff、mypy、eslint 的工作。
- 不執行你的測試，所以 `untested-function` 是啟發式的，它會有偽陰性（有測試但沒提到函式名）也會有偽陽性（用 fixture 間接測到）。它的定位是提醒，預設也只是 warn。
- `hardcoded-secret` 靠形狀與命名判斷，不做熵值分析，也不掃 git 歷史。要清理已經進到歷史裡的憑證，請用 `git filter-repo` 之類的工具，並且記得作廢重發。
- Python 之外的語言只有基於行的檢查，沒有 AST。

## 開發

```bash
pip install -e ".[dev]"
pytest
```

這個 repo 用自己的規則檢查自己的 pull request（見 `.github/workflows/ci.yml` 的 `self-check` job）。目前的自我檢查是乾淨的，`--strict` 也是。

新增一條規則：在 `src/ai_diff_gate/rules/` 放一個模組，提供 `RULE` 名稱與 `check(change, severity, ctx) -> list[Finding]`，然後加進 `rules/__init__.py` 的 `ALL`。每條規則都應該有正例與反例的測試，`tests/` 底下的檔案照現有的樣子寫就好。

## 授權

MIT。

---

## English

`ai-diff-gate` is a pre-commit and CI gate for the failure modes that AI-generated code keeps producing: swallowed exceptions, credentials written into the source, new public functions that no test mentions, and leftover debug statements.

It only looks at the lines a change adds, has no third-party dependencies, and runs on Python 3.11 or newer. Rule severities are configurable in `pyproject.toml`, findings can be suppressed per line or per file, and `--format github` annotates a pull request diff directly. Run `ai-diff-gate --help` for the full option list.
