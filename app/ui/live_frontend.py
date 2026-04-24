"""Live frontend template that calls the existing analysis APIs."""

import json


UID_TRANSITION_STEP_DURATION_MS = 1000
UID_TRANSITION_TEXTS = [
    "正在唤醒多智能体系统...",
    "App画像Agent：正在提取安装列表与分类标签...",
    "行为画像Agent：正在分析埋点行为与活跃度...",
    "征信画像Agent：正在解析征信报告与风险结果...",
    "综合画像Agent：正在进行三维整合推理...",
]


LIVE_FRONTEND_HTML = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>多 Agent 用户画像分析平台</title>
    <style>
      html, body {
        margin: 0;
        padding: 0;
        min-height: 100%;
        background: #f8fafc;
      }
      #boot-fallback {
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 24px;
        box-sizing: border-box;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      }
      #boot-fallback .boot-card {
        width: 100%;
        max-width: 720px;
        background: #ffffff;
        border: 1px solid #cbd5e1;
        border-radius: 16px;
        padding: 20px 22px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
        color: #0f172a;
      }
      #boot-fallback .boot-title {
        margin: 0 0 10px;
        font-size: 20px;
        font-weight: 700;
      }
      #boot-fallback .boot-text {
        margin: 0;
        font-size: 14px;
        line-height: 1.7;
        color: #334155;
      }
      #boot-error {
        margin-top: 10px;
        color: #dc2626;
        font-size: 14px;
        line-height: 1.6;
        word-break: break-word;
      }
      @keyframes heroBreathe {
        0%, 100% {
          transform: scale(0.96);
          opacity: 0.28;
        }
        50% {
          transform: scale(1.05);
          opacity: 0.5;
        }
      }
      @keyframes heroBreatheSoft {
        0%, 100% {
          transform: scale(0.98);
          opacity: 0.2;
        }
        50% {
          transform: scale(1.08);
          opacity: 0.36;
        }
      }
    </style>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
    <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
</head>
<body class="bg-slate-50">
    <div id="boot-fallback" class="min-h-screen flex items-center justify-center px-6">
      <div class="boot-card">
        <h2 class="boot-title">页面初始化中...</h2>
        <p class="boot-text">
          如果一直停留在此页面，请打开浏览器开发者工具 Console 查看前端错误。
        </p>
        <p class="boot-text">
          常见原因：网络无法访问 CDN（unpkg / tailwindcdn）。
        </p>
        <p id="boot-error"></p>
      </div>
    </div>
    <noscript>
      <div style="padding: 16px; color: #dc2626; font-size: 14px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;">
        当前浏览器禁用了 JavaScript，页面无法渲染。请启用 JavaScript 后重试。
      </div>
    </noscript>
    <div id="root"></div>

    <script>
      window.addEventListener('error', function(event) {
        var errorEl = document.getElementById('boot-error');
        if (errorEl) {
          errorEl.textContent = String(event.message || '前端脚本加载失败');
        }
      });
      window.addEventListener('unhandledrejection', function(event) {
        var reason = event && event.reason ? String(event.reason) : '前端 Promise 异常';
        var errorEl = document.getElementById('boot-error');
        if (errorEl) {
          errorEl.textContent = reason;
        }
      });
    </script>

    <script type="text/babel">
        const { useEffect, useState } = React;
        const { createRoot } = ReactDOM;

        function createIcon(symbol) {
          return function Icon({ className = '' }) {
            return <span className={`inline-flex items-center justify-center ${className}`}>{symbol}</span>;
          };
        }

        const Activity = createIcon('•');
        const AlertCircle = createIcon('!');
        const Bot = createIcon('🤖');
        const BrainCircuit = createIcon('🧠');
        const ChevronRight = createIcon('›');
        const CreditCard = createIcon('💳');
        const Database = createIcon('◉');
        const FileUp = createIcon('⤴');
        const MousePointerClick = createIcon('⌖');
        const Network = createIcon('⌬');
        const PieChart = createIcon('◔');
        const Search = createIcon('⌕');
        const ShieldCheck = createIcon('✓');
        const ShoppingCart = createIcon('🛒');
        const Smartphone = createIcon('📱');
        const Target = createIcon('◎');
        const TrendingUp = createIcon('↗');

        const Calendar = createIcon('📅');

        const UID_PATTERN = /^\\d{18}$/;

        const FALLBACK_RESULT = {
          uid: 'user_001',
          app_profile: buildEmptyAgentOutput('暂无 App 画像结果'),
          behavior_profile: buildEmptyAgentOutput('暂无行为画像结果'),
          credit_profile: buildEmptyAgentOutput('暂无征信画像结果'),
          comprehensive_profile: buildEmptyAgentOutput('暂无综合画像结果')
        };

        const UID_TRANSITION_STEP_DURATION_MS = __UID_TRANSITION_STEP_DURATION_MS__;
        const LOADING_TEXTS = __UID_TRANSITION_TEXTS__;

        const TAB_MODULE_MAP = {
          comprehensive: 'comprehensive',
          app: 'app',
          behavior: 'behavior',
          credit: 'credit'
        };

        const MODULE_RESULT_MAP = {
          comprehensive: 'comprehensive_profile',
          app: 'app_profile',
          behavior: 'behavior_profile',
          credit: 'credit_profile'
        };

        const MODULE_FALLBACK_SUMMARY = {
          comprehensive: '暂无综合画像结果',
          app: '暂无 App 画像结果',
          behavior: '暂无行为画像结果',
          credit: '暂无征信画像结果'
        };

        function createInitialModuleStates() {
          return {
            comprehensive: { status: 'idle', error: '' },
            app: { status: 'idle', error: '' },
            behavior: { status: 'idle', error: '' },
            credit: { status: 'idle', error: '' }
          };
        }

        function formatDateTimeLocal(date = new Date()) {
          const safeDate = date instanceof Date ? date : new Date();
          const year = safeDate.getFullYear();
          const month = String(safeDate.getMonth() + 1).padStart(2, '0');
          const day = String(safeDate.getDate()).padStart(2, '0');
          const hours = String(safeDate.getHours()).padStart(2, '0');
          const minutes = String(safeDate.getMinutes()).padStart(2, '0');
          return `${year}-${month}-${day}T${hours}:${minutes}`;
        }

        function normalizeApplicationTime(value) {
          if (typeof value !== 'string' || !value.trim()) {
            return '';
          }
          const parsed = new Date(value);
          return Number.isNaN(parsed.getTime()) ? '' : parsed.toISOString();
        }

        function BrandMark({ className = '' }) {
          return (
            <svg viewBox="0 0 92 92" fill="none" className={className} aria-hidden="true">
              <path
                d="M37 18c-9.2 0-17 7.4-17 16.6 0 4.1 1.6 7.9 4.3 10.8-2.7 2.9-4.3 6.7-4.3 10.8C20 65.6 27.8 73 37 73h7.6v-8.2H37c-4.8 0-8.7-3.8-8.7-8.6 0-4.7 3.9-8.5 8.7-8.5h7.6v-7.1H37c-4.8 0-8.7-3.8-8.7-8.5 0-4.8 3.9-8.6 8.7-8.6 4.6 0 8.3 3.4 8.7 7.8v33.7h8.2V41.3h6.6c5.9 0 10.7 4.7 10.7 10.6S66.4 62.5 60.5 62.5h-1.4v8.2h1.4c10.5 0 18.9-8.4 18.9-18.8S71 33.1 60.5 33.1h-6.6C53 24.5 46 18 37 18Z"
                stroke="#4E86F7"
                strokeWidth="5.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <path d="M14 38.5h9M14 53.5h9M69 23h8" stroke="#4E86F7" strokeWidth="5.2" strokeLinecap="round" />
            </svg>
          );
        }

        function RobotMark({ className = '' }) {
          return (
            <svg viewBox="0 0 160 160" fill="none" className={className} aria-hidden="true">
              <path d="M80 24v20m0-20H60m20 20h18c11 0 20 9 20 20v30c0 11-9 20-20 20H62c-11 0-20-9-20-20V64c0-11 9-20 20-20h18Z" stroke="#3467E6" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M42 82H26m108 0h-16" stroke="#3467E6" strokeWidth="8" strokeLinecap="round" />
              <rect x="64" y="72" width="10" height="24" rx="5" fill="#3467E6" />
              <rect x="86" y="72" width="10" height="24" rx="5" fill="#3467E6" />
            </svg>
          );
        }

        function SearchMark({ className = '' }) {
          return (
            <svg viewBox="0 0 32 32" fill="none" className={className} aria-hidden="true">
              <circle cx="14" cy="14" r="8.5" stroke="#94A3B8" strokeWidth="2.8" />
              <path d="M20.5 20.5 26 26" stroke="#94A3B8" strokeWidth="2.8" strokeLinecap="round" />
            </svg>
          );
        }

        function CalendarMark({ className = '' }) {
          return (
            <svg viewBox="0 0 32 32" fill="none" className={className} aria-hidden="true">
              <rect x="5.5" y="7.5" width="21" height="19" rx="4" stroke="#94A3B8" strokeWidth="2.4" />
              <path d="M10 5.5v5M22 5.5v5M5.5 13h21" stroke="#94A3B8" strokeWidth="2.4" strokeLinecap="round" />
              <rect x="10.5" y="17" width="3" height="3" rx="1" fill="#94A3B8" />
              <rect x="15.5" y="17" width="3" height="3" rx="1" fill="#94A3B8" />
            </svg>
          );
        }

        function App() {
          const [view, setView] = useState('home');
          const [uid, setUid] = useState('');
          const [uidError, setUidError] = useState('');
          const [applicationTime, setApplicationTime] = useState(formatDateTimeLocal());
          const [activeTab, setActiveTab] = useState('comprehensive');
          const [loadingText, setLoadingText] = useState('');
          const [loadingProgress, setLoadingProgress] = useState(0);
          const [analysisResults, setAnalysisResults] = useState([FALLBACK_RESULT]);
          const [selectedResultIndex, setSelectedResultIndex] = useState(0);
          const [errorMessage, setErrorMessage] = useState('');
          const [selectedFile, setSelectedFile] = useState(null);
          const [analysisMode, setAnalysisMode] = useState('uid-eager');
          const [moduleStates, setModuleStates] = useState(createInitialModuleStates());

          useEffect(() => {
            const fallback = document.getElementById('boot-fallback');
            if (fallback) {
              fallback.remove();
            }
          }, []);

          async function playLoadingSequence() {
            return new Promise((resolve) => {
              let index = 0;
              setLoadingText(LOADING_TEXTS[0] || '正在唤醒多智能体系统...');
              setLoadingProgress(0);

              const intervalId = window.setInterval(() => {
                index += 1;
                if (index < LOADING_TEXTS.length) {
                  setLoadingText(LOADING_TEXTS[index]);
                  setLoadingProgress(index);
                } else {
                  setLoadingProgress(LOADING_TEXTS.length);
                  window.clearInterval(intervalId);
                  window.setTimeout(resolve, Math.round(UID_TRANSITION_STEP_DURATION_MS * 0.35));
                }
              }, UID_TRANSITION_STEP_DURATION_MS);
            });
          }

          async function requestModuleByUid(targetUid, moduleName) {
            const response = await fetch(
              `/api/analyze-module?uid=${encodeURIComponent(targetUid)}&module=${encodeURIComponent(moduleName)}`
            );
            const payload = await response.json().catch(() => ({}));
            if (!response.ok) {
              const detail = objectValue(payload.detail);
              const message = stringValue(
                detail.message,
                stringValue(payload.detail, '模块分析请求失败。')
              );
              const error = new Error(message || '模块分析请求失败。');
              error.httpStatus = response.status;
              error.errorCode = stringValue(detail.code, '');
              throw error;
            }
            return payload;
          }

          async function requestByFile(file) {
            const formData = new FormData();
            formData.append('file', file);

            const response = await fetch('/api/analyze-file', {
              method: 'POST',
              body: formData
            });

            const payload = await response.json().catch(() => ({}));
            if (!response.ok) {
              throw new Error(payload.detail || '文件分析请求失败，请检查文件内容。');
            }

            return payload;
          }

          async function ensureModuleLoaded(tabId) {
            const moduleName = TAB_MODULE_MAP[tabId];
            if (!moduleName) {
              return;
            }
            const currentStatus = moduleStates[moduleName]?.status || 'idle';
            if (currentStatus === 'loading' || currentStatus === 'success') {
              return;
            }
            const selectedResult = analysisResults[selectedResultIndex] || {};
            const targetUid = stringValue(selectedResult.uid, uid.trim());
            if (!targetUid) {
              return;
            }

            await loadModuleForUid(targetUid, moduleName);
          }

          async function loadModuleForUid(targetUid, moduleName) {
            setModuleStates((prev) => ({
              ...prev,
              [moduleName]: { status: 'loading', error: '' }
            }));

            let attempt = 0;
            while (true) {
              attempt += 1;
              try {
                const payload = await requestModuleByUid(targetUid, moduleName);
                if (payload?.status !== 'ok' || !payload?.data) {
                  const backendError = objectValue(payload?.error);
                  const backendMessage = stringValue(backendError.message, '该模块分析失败。');
                  const backendCode = stringValue(backendError.code, '');
                  const backendException = new Error(backendMessage);
                  backendException.errorCode = backendCode;
                  throw backendException;
                }

                const resultKey = MODULE_RESULT_MAP[moduleName];
                const fallbackSummary = MODULE_FALLBACK_SUMMARY[moduleName] || '暂无结果';
                const normalizedModuleResult = normalizeAgentOutput(payload.data, fallbackSummary);

                setAnalysisResults((prev) => {
                  const next = prev.length ? [...prev] : [normalizeAnalysisResult({ uid: targetUid }, targetUid)];
                  const index = 0;
                  const current = next[index] || normalizeAnalysisResult({ uid: targetUid }, targetUid);
                  next[index] = {
                    ...current,
                    [resultKey]: normalizedModuleResult
                  };
                  return next;
                });

                setModuleStates((prev) => ({
                  ...prev,
                  [moduleName]: { status: 'success', error: '' }
                }));
                return true;
              } catch (error) {
                const errorCode = stringValue(error?.errorCode, '').toLowerCase();
                const errorMessage = stringValue(error?.message, '模块分析失败，请稍后重试。');
                const isRateLimited =
                  numberValue(error?.httpStatus, 0) === 429 ||
                  errorCode === 'rate_limited_429' ||
                  /429|RESOURCE_EXHAUSTED|TOO MANY REQUESTS/i.test(errorMessage);

                if (isRateLimited) {
                  const waitSeconds = Math.min(30, 2 + attempt * 2);
                  setModuleStates((prev) => ({
                    ...prev,
                    [moduleName]: {
                      status: 'loading',
                      error: `429 限流，正在进行第 ${attempt} 次重试，${waitSeconds} 秒后自动继续...`
                    }
                  }));
                  await sleep(waitSeconds * 1000);
                  continue;
                }

                setModuleStates((prev) => ({
                  ...prev,
                  [moduleName]: {
                    status: 'error',
                    error: errorMessage || '模块分析失败，请稍后重试。'
                  }
                }));
                return false;
              }
            }
          }

          function preloadAllModules(targetUid) {
            const coreModules = ['app', 'behavior', 'credit'];
            setModuleStates((prev) => ({
              ...prev,
              comprehensive: { status: 'loading', error: '' },
              app: { status: 'loading', error: '' },
              behavior: { status: 'loading', error: '' },
              credit: { status: 'loading', error: '' }
            }));

            Promise.all(coreModules.map((moduleName) => loadModuleForUid(targetUid, moduleName)))
              .then((coreStatuses) => {
                if (coreStatuses.every((item) => item)) {
                  return loadModuleForUid(targetUid, 'comprehensive');
                }
                setModuleStates((prev) => ({
                  ...prev,
                  comprehensive: {
                    status: 'error',
                    error: '综合画像依赖模块未全部成功，已跳过本次自动合成。'
                  }
                }));
                return false;
              })
              .catch(() => {
                setModuleStates((prev) => ({
                  ...prev,
                  comprehensive: {
                    status: 'error',
                    error: '综合画像自动分析失败，请手动重试。'
                  }
                }));
              });
          }

          function handleAnalyze({ mode }) {
            const trimmedUid = uid.trim();
            const normalizedApplicationTime = normalizeApplicationTime(applicationTime);

            if (mode === 'uid' && !trimmedUid) {
              setUidError('请输入 18 位纯数字 UID。');
              setErrorMessage('');
              return;
            }

            if (mode === 'uid' && !UID_PATTERN.test(trimmedUid)) {
              setUidError('UID 格式错误：仅支持 18 位纯数字。');
              setErrorMessage('');
              return;
            }

            if (mode === 'uid' && !normalizedApplicationTime) {
              setUidError('请选择有效的分析参考时间。');
              setErrorMessage('');
              return;
            }

            if (mode === 'file' && !selectedFile) {
              window.alert('请先选择 txt 或 csv 文件');
              return;
            }

            setErrorMessage('');
            setUidError('');
            if (mode === 'uid') {
              const normalized = normalizeAnalysisResult({ uid: trimmedUid }, trimmedUid);
              setAnalysisResults([normalized]);
              setSelectedResultIndex(0);
              setActiveTab('comprehensive');
              setAnalysisMode('uid-eager');
              setModuleStates(createInitialModuleStates());
              setLoadingProgress(0);
              setView('loading');
              preloadAllModules(trimmedUid);
              playLoadingSequence().then(() => {
                setView('dashboard');
              });
              return;
            }

            setView('loading');
            Promise.all([requestByFile(selectedFile), playLoadingSequence()])
              .then(([payload]) => {
                const rawResults = Array.isArray(payload?.results) ? payload.results : [];
                if (!rawResults.length) {
                  throw new Error('后端未返回有效画像结果。');
                }
                const normalizedResults = rawResults.map((item, index) =>
                  normalizeAnalysisResult(
                    item,
                    item?.uid || trimmedUid || `user_${index + 1}`
                  )
                );
                setAnalysisResults(normalizedResults);
                setSelectedResultIndex(0);
                setActiveTab('comprehensive');
                setAnalysisMode('batch-full');
                setModuleStates(createInitialModuleStates());
                setView('dashboard');
              })
              .catch((error) => {
                setErrorMessage(error.message || '请求失败，请检查服务是否已启动。');
                setView('home');
              });
          }

          if (view === 'home') {
            return (
              <HomeViewHero
                uid={uid}
                setUid={setUid}
                uidError={uidError}
                setUidError={setUidError}
                applicationTime={applicationTime}
                setApplicationTime={setApplicationTime}
                selectedFile={selectedFile}
                setSelectedFile={setSelectedFile}
                onStartUid={() => handleAnalyze({ mode: 'uid' })}
                onStartFile={() => handleAnalyze({ mode: 'file' })}
                errorMessage={errorMessage}
              />
            );
          }

          if (view === 'loading') {
            return <LoadingView text={loadingText} progress={loadingProgress} />;
          }

          return (
            <DashboardView
              activeTab={activeTab}
              onTabChange={(nextTab) => setActiveTab(nextTab)}
              analysisResults={analysisResults}
              selectedResultIndex={selectedResultIndex}
              setSelectedResultIndex={setSelectedResultIndex}
              analysisMode={analysisMode}
              moduleStates={moduleStates}
              onRetryTab={() => {
                const currentModule = TAB_MODULE_MAP[activeTab];
                if (!currentModule) {
                  return;
                }
                setModuleStates((prev) => ({
                  ...prev,
                  [currentModule]: { status: 'idle', error: '' }
                }));
                ensureModuleLoaded(activeTab);
              }}
              onBack={() => setView('home')}
            />
          );
        }

        function HomeView({
          uid,
          setUid,
          uidError,
          setUidError,
          applicationTime,
          setApplicationTime,
          selectedFile,
          setSelectedFile,
          onStartUid,
          onStartFile,
          errorMessage
        }) {
          return (
            <div className="min-h-screen bg-[#f8fafc] flex flex-col items-center justify-center relative overflow-hidden">
              <div
                className="absolute inset-0 z-0 opacity-20 pointer-events-none"
                style={{
                  backgroundImage: 'radial-gradient(circle at 50% 50%, #3b82f6 2px, transparent 2px)',
                  backgroundSize: '40px 40px'
                }}
              />
              <div className="absolute inset-x-0 top-0 h-72 bg-gradient-to-b from-blue-100/70 to-transparent" />
              <div className="z-10 flex flex-col items-center w-full max-w-3xl px-6">
                <div className="inline-flex items-center gap-2 rounded-full bg-white/80 backdrop-blur px-4 py-2 shadow-sm border border-slate-200 mb-6">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
                  <span className="text-sm text-slate-600">UID 与文件上传均已接通真实后端</span>
                </div>
                <h1 className="text-3xl md:text-4xl font-bold text-slate-800 mb-4 tracking-wide flex items-center gap-3 text-center">
                  <BrainCircuit className="w-10 h-10 text-blue-500" />
                  多智能体用户画像综合分析平台
                </h1>
                <p className="text-slate-500 text-center max-w-2xl mb-12 text-lg leading-8">
                  支持单个 UID 推理，也支持上传 txt/csv 批量分析。
                </p>
                <div className="relative w-64 h-64 mb-12 flex items-center justify-center">
                  <div className="absolute inset-0 bg-blue-500 rounded-full blur-3xl opacity-20 animate-pulse" />
                  <div className="absolute inset-4 border border-blue-300 rounded-full animate-[spin_10s_linear_infinite]" />
                  <div className="absolute inset-8 border border-dashed border-indigo-400 rounded-full animate-[spin_15s_linear_infinite_reverse]" />
                  <div className="relative bg-white p-6 rounded-full shadow-2xl border border-blue-100">
                    <Bot className="w-24 h-24 text-blue-600" strokeWidth={1.5} />
                  </div>
                </div>

                <div className="w-full bg-white p-2 pl-6 rounded-full shadow-lg border border-slate-200 flex items-center gap-4 transition-all focus-within:ring-4 ring-blue-100">
                  <Search className="w-6 h-6 text-slate-400" />
                  <input
                    type="text"
                    className="flex-1 outline-none text-lg text-slate-700 placeholder-slate-400 bg-transparent"
                    placeholder="请输入用户 UID 进行多维画像分析..."
                    value={uid}
                    onChange={(event) => setUid(event.target.value)}
                    onKeyDown={(event) => event.key === 'Enter' && onStartUid()}
                  />
                  <button
                    onClick={onStartUid}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 rounded-full font-medium transition-colors flex items-center gap-2"
                  >
                    开始推理
                    <ChevronRight className="w-5 h-5" />
                  </button>
                </div>

                <div className="w-full mt-5 bg-white/90 backdrop-blur rounded-3xl shadow-lg border border-slate-200 p-5">
                  <div className="flex items-center gap-3 mb-4 text-slate-700">
                    <FileUp className="w-5 h-5 text-blue-600" />
                    <span className="font-semibold">批量文件上传分析</span>
                  </div>
                  <div className="flex flex-col md:flex-row gap-4 items-stretch md:items-center">
                    <label className="flex-1 border border-dashed border-slate-300 rounded-2xl px-4 py-3 bg-slate-50 hover:bg-slate-100 transition-colors cursor-pointer">
                      <input
                        type="file"
                        accept=".txt,.csv"
                        className="hidden"
                        onChange={(event) => setSelectedFile(event.target.files?.[0] || null)}
                      />
                      <div className="text-slate-700 font-medium">
                        {selectedFile ? selectedFile.name : '选择 txt 或 csv 文件'}
                      </div>
                      <div className="text-sm text-slate-400 mt-1">
                        支持 sample_ids.txt / 单列 uid CSV / 含 uid 列 CSV
                      </div>
                    </label>
                    <button
                      onClick={onStartFile}
                      className="bg-slate-800 hover:bg-slate-900 text-white px-6 py-3 rounded-2xl font-medium transition-colors"
                    >
                      上传并分析
                    </button>
                  </div>
                </div>

                {errorMessage ? (
                  <div className="mt-5 w-full rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-red-700 flex items-start gap-3 shadow-sm">
                    <AlertCircle className="w-5 h-5 mt-0.5 shrink-0" />
                    <span>{errorMessage}</span>
                  </div>
                ) : null}
              </div>
            </div>
          );
        }

        function HomeViewHero({
          uid,
          setUid,
          uidError,
          setUidError,
          applicationTime,
          setApplicationTime,
          selectedFile,
          setSelectedFile,
          onStartUid,
          onStartFile,
          errorMessage
        }) {
          return (
            <div className="min-h-screen bg-[#f7fbff] relative overflow-hidden">
              <div
                className="absolute inset-0 z-0 opacity-20 pointer-events-none"
                style={{
                  backgroundImage: 'radial-gradient(circle at 50% 50%, #3b82f6 2px, transparent 2px)',
                  backgroundSize: '40px 40px'
                }}
              />
              <div className="absolute inset-x-0 top-0 h-80 bg-gradient-to-b from-blue-100/80 via-blue-50/50 to-transparent" />
              <div
                className="absolute left-1/2 top-28 h-80 w-80 -translate-x-1/2 rounded-full bg-blue-300/25 blur-3xl"
                style={{ animation: 'heroBreathe 5s ease-in-out infinite' }}
              />
              <div
                className="absolute left-1/2 top-28 h-[360px] w-[360px] -translate-x-1/2 rounded-full bg-blue-200/20 blur-[88px]"
                style={{ animation: 'heroBreatheSoft 5.8s ease-in-out infinite' }}
              />

              <div className="relative z-10 mx-auto flex w-full max-w-6xl flex-col items-center px-6 pt-10 pb-16">
                <div className="inline-flex items-center gap-2 rounded-full bg-white/90 backdrop-blur px-5 py-2.5 shadow-sm border border-slate-200 mb-8">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
                  <span className="text-sm text-slate-600">UID 与文件上传均已接通真实后端</span>
                </div>

                <div className="text-center">
                  <h1 className="text-[34px] leading-tight md:text-[48px] font-black text-slate-800 tracking-[-0.03em] flex items-center justify-center gap-3">
                    <BrandMark className="w-10 h-10 md:w-12 md:h-12 shrink-0" />
                    多智能体用户画像综合分析平台
                  </h1>
                  <p className="mt-5 text-slate-500 text-center max-w-3xl text-lg md:text-[20px] leading-9">
                    支持单个 UID 推理，也支持上传 txt/csv 批量分析。
                  </p>
                </div>

                <div className="relative mt-12 mb-10 flex h-[330px] w-full items-center justify-center">
                  <div
                    className="absolute h-[300px] w-[300px] rounded-full bg-blue-400/15 blur-3xl"
                    style={{ animation: 'heroBreathe 5.2s ease-in-out infinite' }}
                  />
                  <div className="absolute h-[308px] w-[308px] rounded-full border border-blue-300/75" />
                  <div className="absolute h-[232px] w-[232px] rounded-full border border-dashed border-blue-400/60" />
                  <div className="relative flex h-[198px] w-[198px] items-center justify-center rounded-full bg-white shadow-[0_28px_80px_rgba(59,130,246,0.18)] border border-blue-100">
                    <RobotMark className="w-[108px] h-[108px]" />
                  </div>
                </div>

                <div className="w-full max-w-5xl rounded-[34px] border border-white/80 bg-white/92 p-4 shadow-[0_18px_60px_rgba(15,23,42,0.10)] backdrop-blur">
                  <div className="flex flex-col gap-4">
                    <div className="flex flex-col gap-4 xl:flex-row xl:items-center">
                      <div className="flex-1 rounded-[28px] bg-slate-50/95 border border-slate-100 px-5 py-4 transition-all focus-within:ring-4 ring-blue-100">
                        <div className="flex items-center gap-4">
                          <SearchMark className="w-8 h-8 shrink-0" />
                          <input
                            type="text"
                            className="w-full outline-none text-lg md:text-[20px] text-slate-700 placeholder-slate-400 bg-transparent"
                            placeholder="请输入用户 UID 进行多维画像分析"
                            value={uid}
                            onChange={(event) => {
                              setUid(event.target.value.replace(/\s+/g, ''));
                              if (uidError) {
                                setUidError('');
                              }
                            }}
                            onKeyDown={(event) => event.key === 'Enter' && onStartUid()}
                          />
                        </div>
                      </div>

                      <div className="flex items-center gap-3 rounded-[28px] border border-slate-200 bg-slate-50/90 px-5 py-4 min-w-[280px] xl:min-w-[300px]">
                        <CalendarMark className="w-5 h-5 shrink-0" />
                        <input
                          type="datetime-local"
                          className="w-full outline-none text-base text-slate-700 bg-transparent"
                          value={applicationTime}
                          onChange={(event) => setApplicationTime(event.target.value)}
                        />
                      </div>

                      <button
                        onClick={onStartUid}
                        className="h-[72px] min-w-[210px] rounded-[28px] bg-blue-600 px-8 text-xl font-semibold text-white shadow-[0_16px_36px_rgba(37,99,235,0.35)] transition-all hover:-translate-y-0.5 hover:bg-blue-700 flex items-center justify-center gap-3"
                      >
                        开始推理
                        <ChevronRight className="w-5 h-5" />
                      </button>
                    </div>

                    {uidError ? (
                      <div className="flex items-center gap-2 px-4 text-base text-red-600">
                        <AlertCircle className="w-5 h-5 shrink-0" />
                        <span>{uidError}</span>
                      </div>
                    ) : null}

                    <div className="px-4 text-[15px] leading-7 text-slate-500">
                      App画像会基于该申请时间计算安装时间衰减、近7天/30天借贷风险和页面时间线。
                    </div>
                  </div>
                </div>

                <div className="w-full max-w-5xl mt-7 bg-white/92 backdrop-blur rounded-[30px] shadow-[0_18px_56px_rgba(15,23,42,0.08)] border border-slate-200 p-6">
                  <div className="flex items-center gap-3 mb-5 text-slate-700">
                    <FileUp className="w-6 h-6 text-blue-600" />
                    <span className="text-2xl font-bold">批量文件上传分析</span>
                  </div>
                  <div className="flex flex-col lg:flex-row gap-5 items-stretch lg:items-center">
                    <label className="flex-1 border border-dashed border-slate-300 rounded-[24px] px-5 py-5 bg-slate-50 hover:bg-slate-100 transition-colors cursor-pointer">
                      <input
                        type="file"
                        accept=".txt,.csv"
                        className="hidden"
                        onChange={(event) => setSelectedFile(event.target.files?.[0] || null)}
                      />
                      <div className="text-slate-700 text-lg font-medium">
                        {selectedFile ? selectedFile.name : '选择 txt 或 csv 文件'}
                      </div>
                      <div className="text-base text-slate-400 mt-2">
                        支持 sample_ids.txt / 单列 uid CSV / 含 uid 列 CSV
                      </div>
                    </label>
                    <button
                      onClick={onStartFile}
                      className="min-w-[180px] rounded-[22px] bg-slate-800 hover:bg-slate-900 text-white px-8 py-5 text-xl font-semibold transition-colors"
                    >
                      上传并分析
                    </button>
                  </div>
                </div>

                {errorMessage ? (
                  <div className="mt-6 w-full max-w-5xl rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-red-700 flex items-start gap-3 shadow-sm">
                    <AlertCircle className="w-5 h-5 mt-0.5 shrink-0" />
                    <span>{errorMessage}</span>
                  </div>
                ) : null}
              </div>
            </div>
          );
        }

        function LoadingView({ text, progress }) {
          return (
            <div className="min-h-screen bg-[#141f37] flex flex-col items-center justify-center text-white overflow-hidden">
              <div className="relative mb-11 flex h-48 w-48 items-center justify-center">
                <div className="absolute inset-0 rounded-full border border-[#2b4f91]" />
                <div className="absolute inset-[15px] rounded-full border border-dashed border-[#3f6fcb]/55" />
                <div className="absolute inset-0 rounded-full border-[4px] border-[#25457d]" />
                <div className="absolute inset-0 animate-spin rounded-full border-[4px] border-transparent border-t-[#4d8dff] border-r-[#4d8dff]" style={{ animationDuration: `${UID_TRANSITION_STEP_DURATION_MS}ms` }} />
                <div className="absolute inset-[28px] rounded-full bg-[#18284a] shadow-[0_0_0_1px_rgba(61,102,179,0.28),0_0_42px_rgba(30,64,175,0.12)]" />
                <div className="relative z-10 flex h-24 w-24 items-center justify-center rounded-full border border-[#31539a]/70 bg-[#1a2b4d] shadow-[inset_0_0_28px_rgba(37,99,235,0.08)]">
                  <BrandMark className="h-11 w-11 text-[#5b95ff]" />
                </div>
              </div>
              <h2 className="mb-5 text-[22px] font-semibold tracking-[0.03em] text-[#6aa0ff] md:text-[34px]">
                AI 智能体矩阵运算中
              </h2>
              <p className="max-w-3xl px-6 text-center text-[18px] leading-8 text-slate-300 transition-all duration-300 md:text-[20px]">
                {stringValue(text, '正在唤醒多智能体系统...')}
              </p>
            </div>
          );
        }

        function DashboardView({
          activeTab,
          onTabChange,
          analysisResults,
          selectedResultIndex,
          setSelectedResultIndex,
          analysisMode,
          moduleStates,
          onRetryTab,
          onBack
        }) {
          const selectedResult = analysisResults[selectedResultIndex] || FALLBACK_RESULT;
          const uid = selectedResult.uid || 'unknown_user';
          const activeModule = TAB_MODULE_MAP[activeTab] || 'comprehensive';
          const activeModuleState = moduleStates?.[activeModule] || { status: 'idle', error: '' };
          const tabs = [
            { id: 'comprehensive', title: '综合画像', sub: '综合聚合', icon: Network, bg: 'from-amber-400 to-fuchsia-600', shadow: 'shadow-fuchsia-500/30' },
            { id: 'app', title: 'App画像', sub: '应用安装', icon: Smartphone, bg: 'from-cyan-400 to-blue-600', shadow: 'shadow-blue-500/30' },
            { id: 'behavior', title: '行为画像', sub: '行为轨迹', icon: Activity, bg: 'from-orange-400 to-red-500', shadow: 'shadow-red-500/30' },
            { id: 'credit', title: '征信画像', sub: '信用报告', icon: CreditCard, bg: 'from-slate-500 to-slate-700', shadow: 'shadow-slate-500/30' }
          ];

          return (
            <div className="min-h-screen bg-slate-50 flex flex-col">
              <header className="bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between sticky top-0 z-50">
                <div className="flex items-center gap-3">
                  <button onClick={onBack} className="p-2 hover:bg-slate-100 rounded-full text-slate-500 transition-colors">
                    <ChevronRight className="w-6 h-6 rotate-180" />
                  </button>
                  <div className="w-10 h-10 bg-blue-600 rounded-full flex items-center justify-center"><Bot className="w-6 h-6 text-white" /></div>
                  <div>
                    <h1 className="text-xl font-bold text-slate-800">Multi-Agent Profiling System</h1>
                    <p className="text-xs text-slate-500">当前用户 UID: {uid}</p>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="text-sm text-slate-500">当前模式: <span className="font-semibold text-slate-700 bg-slate-100 px-2 py-1 rounded">api-live</span></span>
                  <span className="text-sm text-slate-500">返回结果数: <span className="text-blue-600 font-semibold">{analysisResults.length}</span></span>
                </div>
              </header>

              <main className="flex-1 max-w-7xl w-full mx-auto p-6 flex flex-col gap-6">
                <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
                  <div className="text-sm font-semibold text-slate-700 mb-3">用户结果切换</div>
                  <div className="flex gap-2 overflow-x-auto pb-1">
                    {analysisResults.map((item, index) => {
                      const isActive = selectedResultIndex === index;
                      const label = item.uid || `user_${index + 1}`;
                      return (
                        <button
                          key={`${label}-${index}`}
                          onClick={() => setSelectedResultIndex(index)}
                          className={`px-4 py-2 rounded-xl text-sm font-medium whitespace-nowrap border transition-colors ${
                            isActive
                              ? 'bg-blue-600 text-white border-blue-600'
                              : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                          }`}
                        >
                          {label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                  {tabs.map(tab => {
                    const isActive = activeTab === tab.id;
                    const Icon = tab.icon;
                    const moduleName = TAB_MODULE_MAP[tab.id];
                    const status = moduleStates?.[moduleName]?.status || 'idle';
                    return (
                      <button key={tab.id} onClick={() => onTabChange(tab.id)} className={`relative overflow-hidden rounded-xl p-5 text-left transition-all duration-300 transform ${isActive ? `scale-105 shadow-xl ${tab.shadow} ring-2 ring-white ring-offset-2` : 'hover:scale-105 shadow-md hover:shadow-lg opacity-80 hover:opacity-100'} bg-gradient-to-br ${tab.bg}`}>
                        <div className="relative z-10 flex justify-between items-start">
                          <div>
                            <h3 className="text-xl font-bold text-white mb-1">{tab.title}</h3>
                            <p className="text-xs text-white/80 uppercase tracking-wider">{tab.sub}</p>
                            {analysisMode.startsWith('uid') ? (
                              <p className="text-[11px] text-white/90 mt-2">
                                {status === 'success' ? '已完成' : status === 'loading'
                                  ? (stringValue(moduleStates?.[moduleName]?.error, '').includes('429') ? '429重试中...' : '分析中...')
                                  : status === 'error' ? '模块报错' : '待分析'}
                              </p>
                            ) : null}
                          </div>
                          <Icon className={`w-8 h-8 text-white ${isActive ? 'animate-pulse' : 'opacity-70'}`} />
                        </div>
                        <div className="absolute -bottom-6 -right-6 w-24 h-24 bg-white opacity-10 rounded-full blur-xl"></div>
                        <div className="absolute top-0 right-0 w-full h-full bg-gradient-to-t from-black/20 to-transparent pointer-events-none"></div>
                      </button>
                    );
                  })}
                </div>

                <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-8 min-h-[560px]">
                  {analysisMode.startsWith('uid') ? (
                    <ModuleStatusPanel
                      state={activeModuleState}
                      onRetry={onRetryTab}
                    >
                      {activeTab === 'comprehensive' && <ComprehensivePanel profile={selectedResult.comprehensive_profile} />}
                      {activeTab === 'app' && <AppPanel profile={selectedResult.app_profile} />}
                      {activeTab === 'behavior' && <BehaviorPanel profile={selectedResult.behavior_profile} uid={selectedResult.uid} />}
                      {activeTab === 'credit' && <CreditPanel profile={selectedResult.credit_profile} />}
                    </ModuleStatusPanel>
                  ) : (
                    <>
                      {activeTab === 'comprehensive' && <ComprehensivePanel profile={selectedResult.comprehensive_profile} />}
                      {activeTab === 'app' && <AppPanel profile={selectedResult.app_profile} />}
                      {activeTab === 'behavior' && <BehaviorPanel profile={selectedResult.behavior_profile} uid={selectedResult.uid} />}
                      {activeTab === 'credit' && <CreditPanel profile={selectedResult.credit_profile} />}
                    </>
                  )}
                </div>
              </main>
            </div>
          );
        }

        function ModuleStatusPanel({ state, onRetry, children }) {
          const status = state?.status || 'idle';
          if (status === 'loading') {
            return (
              <div className="h-full min-h-[500px] flex flex-col items-center justify-center text-center">
                <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-500 rounded-full animate-spin mb-4" />
                <div className="text-lg font-semibold text-slate-800">正在分析该模块</div>
                <div className="text-sm text-slate-500 mt-2">请稍候，等待后端分析完成后自动渲染。</div>
                {stringValue(state?.error, '') && (
                  <div className="mt-3 text-xs text-amber-600 bg-amber-50 border border-amber-200 rounded-full px-4 py-1.5">
                    {stringValue(state?.error, '')}
                  </div>
                )}
              </div>
            );
          }
          if (status === 'error') {
            return (
              <div className="h-full min-h-[500px] flex flex-col items-center justify-center text-center">
                <div className="w-full max-w-2xl rounded-2xl border border-red-200 bg-red-50 px-5 py-5 text-red-700">
                  <div className="font-semibold text-lg mb-2">该子页面分析失败</div>
                  <div className="text-sm break-words">{stringValue(state?.error, '未知错误')}</div>
                  <button
                    onClick={onRetry}
                    className="mt-4 bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg text-sm"
                  >
                    重试当前子页面
                  </button>
                </div>
              </div>
            );
          }
          if (status === 'idle') {
            return (
              <div className="h-full min-h-[500px] flex flex-col items-center justify-center text-center">
                <div className="text-lg font-semibold text-slate-800">该子页面尚未分析</div>
                <div className="text-sm text-slate-500 mt-2">该模块尚未触发分析，请点击卡片加载。</div>
              </div>
            );
          }
          return children;
        }

        function ComprehensivePanelLegacy({ profile }) {
          const structured = profile?.structured_result || {};
          const metrics = objectValue(structured.metrics);
          const tags = arrayValue(structured.tags);
          const riskLevel = stringValue(metrics.risk_level, 'unknown');
          const segment = stringValue(metrics.segment, 'unknown');
          const valueSignal = stringValue(metrics.value_signal_level, 'unknown');
          const conflictCount = numberValue(metrics.conflict_count, 0);
          const conflictExplanations = arrayValue(metrics.conflict_explanations);
          const conflictText = stringValue(conflictExplanations[0], 'No detailed conflict explanation.');
          return (
            <div className="animate-in fade-in duration-500">
              <div className="flex items-center gap-3 mb-8 pb-4 border-b border-slate-100"><Network className="w-8 h-8 text-fuchsia-600" /><h2 className="text-2xl font-bold text-slate-800">Skill 4: 综合画像 Agent 结论</h2></div>
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
                <div className="xl:col-span-2 bg-slate-50 rounded-xl p-6 border border-slate-200 flex flex-col items-center justify-center min-h-[320px]">
                  <div className="text-center mb-6 text-slate-500">整合三维画像 → 用户标签体系</div>
                  <div className="relative w-full max-w-md h-64">
                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-24 h-24 bg-fuchsia-100 rounded-full flex items-center justify-center border-4 border-fuchsia-500 z-10 shadow-lg"><span className="font-bold text-fuchsia-700">综合判定</span></div>
                    <div className="absolute top-4 left-4 w-20 h-20 bg-blue-50 rounded-full flex items-center justify-center border-2 border-blue-400"><span className="text-xs font-semibold text-blue-700">App 偏好</span></div>
                    <div className="absolute bottom-4 left-1/4 w-20 h-20 bg-orange-50 rounded-full flex items-center justify-center border-2 border-orange-400"><span className="text-xs font-semibold text-orange-700">行为活跃</span></div>
                    <div className="absolute top-12 right-8 w-20 h-20 bg-slate-100 rounded-full flex items-center justify-center border-2 border-slate-500"><span className="text-xs font-semibold text-slate-700">征信状态</span></div>
                    <svg className="absolute inset-0 w-full h-full">
                      <line x1="20%" y1="20%" x2="50%" y2="50%" stroke="#cbd5e1" strokeWidth="2" strokeDasharray="4" />
                      <line x1="30%" y1="80%" x2="50%" y2="50%" stroke="#cbd5e1" strokeWidth="2" strokeDasharray="4" />
                      <line x1="80%" y1="30%" x2="50%" y2="50%" stroke="#cbd5e1" strokeWidth="2" strokeDasharray="4" />
                    </svg>
                  </div>
                </div>
                <div className="space-y-4">
                  <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                    <h3 className="text-lg font-bold text-slate-800 mb-3 flex items-center gap-2"><ShieldCheck className="w-5 h-5 text-green-500" /> 用户核心标签</h3>
                    <div className="flex flex-wrap gap-2">
                      {tags.length ? tags.map((tag) => <span key={tag} className="bg-purple-100 text-purple-700 px-3 py-1 rounded-full text-sm font-medium">{tag}</span>) : <span className="text-sm text-slate-400">暂无标签</span>}
                    </div>
                  </div>
                  <div className="bg-slate-800 rounded-xl p-5 shadow-sm text-slate-300 font-mono text-xs overflow-hidden h-56 relative">
                    <div className="absolute top-0 right-0 bg-slate-700 px-2 py-1 text-slate-400 rounded-bl-lg">LLM Output</div>
                    <p className="mt-6 text-green-400">&gt; 分析完成。</p>
                    <p className="mt-2">&gt; {stringValue(profile.summary, '暂无综合分析结论')}</p>
                    <p className="mt-2">&gt; Persona: {stringValue(structured.persona, 'unknown')}</p>
                    <p className="mt-2">&gt; Segment: {segment} / Value: {valueSignal}</p>
                    <p className="mt-2 text-slate-400">&gt; {conflictCount} conflict(s): {conflictText}</p>
                    <p className="text-white mt-4 font-bold">Risk Label: {toRiskLabel(riskLevel)}</p>
                  </div>
                </div>
              </div>
            </div>
          );
        }

        function ComprehensivePanel({ profile }) {
          const structured = objectValue(profile?.structured_result);
          const metrics = objectValue(structured.metrics);
          const overview = objectValue(structured.overview);
          const foundation = objectValue(structured.foundation);
          const behaviorInsight = objectValue(structured.behavior_insight);
          const riskFinance = objectValue(structured.risk_finance);
          const conflictResolution = objectValue(structured.conflict_resolution);
          const llmDiagnosis = objectValue(structured.llm_diagnosis);
          const upstreamStatus = objectValue(structured.upstream_status);
          const tags = arrayValue(riskFinance.core_tags).length
            ? arrayValue(riskFinance.core_tags)
            : arrayValue(structured.tags);
          const missingModules = arrayValue(overview.missing_modules).length
            ? arrayValue(overview.missing_modules)
            : arrayValue(riskFinance.missing_modules);
          const segment = stringValue(overview.segment, stringValue(metrics.segment, 'S6'));
          const riskLevel = stringValue(metrics.risk_level, 'unknown');
          const valueSignal = stringValue(metrics.value_signal_level, 'unknown');
          const conflictCount = numberValue(metrics.conflict_count, 0);
          const conflictExplanations = arrayValue(metrics.conflict_explanations);
          const conflictText = stringValue(
            conflictResolution.conflict_text,
            stringValue(conflictExplanations[0], '暂无详细冲突说明。')
          );
          const headline = stringValue(
            structured.headline,
            stringValue(llmDiagnosis.primary_text, stringValue(profile.summary, '暂无综合画像结果'))
          );
          const riskLabel = stringValue(overview.risk_label, toRiskLabel(riskLevel));
          const valueLabel = stringValue(
            overview.value_label,
            valueSignal === 'high' ? '高潜价值' : valueSignal === 'medium' ? '基础价值' : '低活跃价值'
          );
          const confidenceLabel = stringValue(
            overview.confidence_label,
            stringValue(metrics.confidence_level, '低')
          );
          const currentStateLabel = stringValue(
            overview.current_state_label,
            stringValue(foundation.current_state, '规则聚合回退')
          );
          const foundationPersona = stringValue(
            foundation.persona,
            stringValue(structured.persona, 'unknown')
          );
          const behaviorSummary = stringValue(
            behaviorInsight.summary,
            '暂无行为偏好总结。'
          );
          const signalNote = stringValue(
            behaviorInsight.signal_note,
            '暂无关键行为信号。'
          );
          const behaviorSignal = stringValue(behaviorInsight.behavior_signal, '待补充');
          const decisionPreference = stringValue(
            behaviorInsight.decision_preference,
            '待补充'
          );
          const financeNote = stringValue(riskFinance.note, '暂无补充说明。');
          const growthActions = arrayValue(llmDiagnosis.growth_actions).length
            ? arrayValue(llmDiagnosis.growth_actions)
            : ['暂无增长建议。'];
          const riskActions = arrayValue(llmDiagnosis.risk_actions).length
            ? arrayValue(llmDiagnosis.risk_actions)
            : ['暂无风险建议。'];
          const moduleMeta = [
            { key: 'app', label: 'App画像' },
            { key: 'behavior', label: '行为画像' },
            { key: 'credit', label: '征信画像' }
          ];

          function moduleTone(status) {
            const value = stringValue(status, 'missing').toLowerCase();
            if (value === 'ok') return 'bg-emerald-50 text-emerald-700 border-emerald-200';
            if (value === 'degraded') return 'bg-amber-50 text-amber-700 border-amber-200';
            if (value === 'error') return 'bg-red-50 text-red-700 border-red-200';
            return 'bg-slate-100 text-slate-600 border-slate-200';
          }

          function confidenceTone(label) {
            const value = stringValue(label, '低');
            if (value === '高') return 'bg-emerald-50 text-emerald-700 border-emerald-200';
            if (value === '中') return 'bg-amber-50 text-amber-700 border-amber-200';
            return 'bg-slate-100 text-slate-600 border-slate-200';
          }

          return (
            <div className="animate-in fade-in duration-500">
              <div className="flex items-start justify-between gap-4 mb-6 pb-4 border-b border-slate-100">
                <div className="flex items-start gap-3">
                  <Network className="w-8 h-8 text-fuchsia-600" />
                  <div>
                    <h2 className="text-2xl font-bold text-slate-800">Skill 4: 综合画像与客群归因分析</h2>
                    <p className="mt-2 text-sm leading-6 text-slate-500 max-w-3xl">{headline}</p>
                  </div>
                </div>
                <div className="flex flex-wrap justify-end gap-2">
                  <span className={`px-3 py-1.5 rounded-full text-xs font-semibold border ${confidenceTone(confidenceLabel)}`}>{currentStateLabel}</span>
                  <span className={`px-3 py-1.5 rounded-full text-xs font-semibold border ${confidenceTone(confidenceLabel)}`}>置信度 {confidenceLabel}</span>
                </div>
              </div>

              <div className="flex flex-wrap gap-2 mb-6">
                {moduleMeta.map((item) => {
                  const payload = objectValue(upstreamStatus[item.key]);
                  const moduleStatus = stringValue(payload.status, 'missing');
                  const moduleLabel = stringValue(payload.label, '待补充');
                  return (
                    <span key={item.key} className={`px-3 py-1.5 rounded-full text-xs font-medium border ${moduleTone(moduleStatus)}`}>
                      {item.label}: {moduleLabel}
                    </span>
                  );
                })}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                <div className="bg-gradient-to-br from-fuchsia-600 to-indigo-700 rounded-2xl p-6 shadow-lg text-white relative overflow-hidden">
                  <div className="absolute -right-6 -bottom-6 opacity-15"><Network className="w-36 h-36" /></div>
                  <div className="relative z-10">
                    <p className="text-white/80 text-sm font-semibold mb-2 flex items-center gap-2"><Target className="w-4 h-4" /> 最终客群归属</p>
                    <h3 className="text-3xl font-black mb-2 tracking-wide">{segment}</h3>
                    <p className="text-sm leading-6 text-white/90">{foundationPersona}</p>
                    <div className="inline-flex mt-4 bg-white/15 px-3 py-1 rounded-full text-xs font-medium border border-white/20">
                      {missingModules.length ? `缺失: ${missingModules.join(' / ')}` : '三模块信号齐备'}
                    </div>
                  </div>
                </div>

                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex items-center justify-between relative overflow-hidden">
                  <div className="absolute top-0 right-0 w-16 h-16 bg-emerald-50 rounded-bl-full"></div>
                  <div className="relative z-10">
                    <p className="text-slate-500 text-sm font-bold mb-1">综合风险等级</p>
                    <h3 className="text-2xl font-bold text-emerald-600 mb-1">{riskLabel}</h3>
                    <p className="text-xs text-slate-400">{stringValue(riskFinance.overall_risk, financeNote)}</p>
                  </div>
                  <div className="w-14 h-14 rounded-full bg-emerald-100 flex items-center justify-center text-emerald-600 shadow-sm border border-emerald-200/60">
                    <ShieldCheck className="w-7 h-7" />
                  </div>
                </div>

                <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex items-center justify-between relative overflow-hidden">
                  <div className="absolute top-0 right-0 w-16 h-16 bg-amber-50 rounded-bl-full"></div>
                  <div className="relative z-10">
                    <p className="text-slate-500 text-sm font-bold mb-1">综合价值等级</p>
                    <h3 className="text-2xl font-bold text-amber-600 mb-1">{valueLabel}</h3>
                    <p className="text-xs text-slate-400">{stringValue(llmDiagnosis.primary_text, '当前价值判断基于综合模块聚合。')}</p>
                  </div>
                  <div className="w-14 h-14 rounded-full bg-amber-100 flex items-center justify-center text-amber-600 shadow-sm border border-amber-200/60">
                    <TrendingUp className="w-7 h-7" />
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                <div className="bg-slate-50/80 border border-slate-200 rounded-2xl p-5">
                  <h4 className="text-sm font-bold text-slate-700 mb-5 flex items-center gap-2"><Target className="w-4 h-4 text-blue-500" /> 基础归因</h4>
                  <ul className="space-y-3">
                    <InfoRow label="Persona" value={foundationPersona} valueClass="text-slate-800" />
                    <InfoRow label="Segment" value={stringValue(foundation.segment, segment)} valueClass="text-slate-800" />
                    <InfoRow label="价值层级" value={stringValue(foundation.value_tier, valueLabel)} valueClass="text-amber-600" />
                    <InfoRow label="当前状态" value={stringValue(foundation.current_state, currentStateLabel)} valueClass="text-emerald-600" />
                    <InfoRow label="年龄/地域" value={`${stringValue(foundation.demographic_hint, '待补充')} / ${stringValue(foundation.region_hint, '待补充')}`} valueClass="text-slate-700" />
                    <InfoRow label="职业/银行化" value={`${stringValue(foundation.occupation_hint, '待补充')} / ${stringValue(foundation.banked_label, '待补充')}`} valueClass="text-slate-700" />
                  </ul>
                </div>

                <div className="bg-slate-50/80 border border-slate-200 rounded-2xl p-5">
                  <h4 className="text-sm font-bold text-slate-700 mb-5 flex items-center gap-2"><Activity className="w-4 h-4 text-emerald-500" /> 行为与偏好</h4>
                  <div className="space-y-4">
                    <div>
                      <p className="text-xs font-semibold text-slate-500 mb-1">综合行为总结</p>
                      <p className="text-sm leading-6 text-slate-700">{behaviorSummary}</p>
                    </div>
                    <div>
                      <p className="text-xs font-semibold text-slate-500 mb-1">关键行为信号</p>
                      <p className="text-sm leading-6 text-slate-700">{signalNote}</p>
                    </div>
                    <InfoRow label="行为信号" value={behaviorSignal} valueClass="text-emerald-600" />
                    <InfoRow label="决策偏好" value={decisionPreference} valueClass="text-slate-800" />
                    <InfoRow label="融合置信度" value={stringValue(behaviorInsight.confidence, confidenceLabel)} valueClass="text-slate-800" />
                  </div>
                </div>

                <div className="bg-slate-50/80 border border-slate-200 rounded-2xl p-5">
                  <h4 className="text-sm font-bold text-slate-700 mb-5 flex items-center gap-2"><CreditCard className="w-4 h-4 text-orange-500" /> 风险与金融</h4>
                  <div className="space-y-4">
                    <InfoRow label="综合风险" value={stringValue(riskFinance.overall_risk, riskLabel)} valueClass="text-emerald-600" />
                    <InfoRow label="信用稳定度" value={stringValue(riskFinance.credit_stability, '待补充')} valueClass="text-slate-800" />
                    <InfoRow label="债务压力" value={stringValue(riskFinance.debt_pressure, '待补充')} valueClass="text-slate-800" />
                    <div>
                      <p className="text-xs font-semibold text-slate-500 mb-2">核心标签</p>
                      <div className="flex flex-wrap gap-2">
                        {tags.length ? tags.slice(0, 6).map((tag) => (
                          <span key={tag} className="px-2.5 py-1 rounded-full text-xs font-semibold bg-orange-50 text-orange-700 border border-orange-100">{tag}</span>
                        )) : <span className="text-sm text-slate-400">暂无标签</span>}
                      </div>
                    </div>
                    <p className="text-sm leading-6 text-slate-500">{financeNote}</p>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-1 bg-gradient-to-b from-amber-50 to-white border border-amber-200 rounded-2xl p-6 shadow-sm relative overflow-hidden">
                  <div className="absolute top-0 left-0 w-1.5 h-full bg-amber-400"></div>
                  <h4 className="text-sm font-bold text-amber-900 mb-5 flex items-center gap-2">
                    <AlertCircle className="w-5 h-5 text-amber-500" /> 多智能体信号冲突校验
                  </h4>
                  <div className="space-y-4">
                    <div className="bg-white p-4 rounded-xl border border-amber-100 shadow-sm">
                      <p className="text-xs text-amber-700 font-bold mb-2">{stringValue(conflictResolution.title, '暂无显著冲突')}</p>
                      <p className="text-[13px] leading-6 text-slate-700">{conflictText}</p>
                    </div>
                    <div className="flex justify-center">
                      <ChevronRight className="w-5 h-5 text-amber-300 rotate-90" />
                    </div>
                    <div className="bg-amber-500 text-white p-4 rounded-xl shadow-md">
                      <p className="text-xs font-bold mb-2">融合判定</p>
                      <p className="text-[13px] leading-6">{stringValue(conflictResolution.resolution_text, '综合维持当前基础判断。')}</p>
                    </div>
                  </div>
                </div>

                <div className="lg:col-span-2 bg-gradient-to-br from-slate-800 to-slate-900 rounded-2xl p-6 shadow-lg text-white">
                  <div className="flex items-center justify-between gap-4 mb-5">
                    <h4 className="text-sm font-bold flex items-center gap-2"><Network className="w-4 h-4 text-fuchsia-300" /> LLM 诊断研判与运营建议</h4>
                    <span className="text-xs font-semibold px-3 py-1 rounded-full border border-white/15 bg-white/10">
                      {conflictCount} 个冲突信号
                    </span>
                  </div>
                  <div className="rounded-xl border border-white/10 bg-white/5 px-4 py-4 text-sm leading-7 text-slate-100">
                    {stringValue(llmDiagnosis.primary_text, headline)}
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5">
                    <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                      <p className="text-xs font-bold text-fuchsia-200 mb-3 flex items-center gap-2"><TrendingUp className="w-4 h-4" /> 增长侧诊断</p>
                      <div className="space-y-3">
                        {growthActions.map((item, index) => (
                          <div key={`${item}-${index}`} className="flex gap-3 text-sm leading-6 text-slate-200">
                            <span className="text-fuchsia-300 mt-1">•</span>
                            <span>{stringValue(item, '暂无增长建议。')}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="rounded-xl border border-white/10 bg-white/5 p-4">
                      <p className="text-xs font-bold text-cyan-200 mb-3 flex items-center gap-2"><ShieldCheck className="w-4 h-4" /> 风险控制建议</p>
                      <div className="space-y-3">
                        {riskActions.map((item, index) => (
                          <div key={`${item}-${index}`} className="flex gap-3 text-sm leading-6 text-slate-200">
                            <span className="text-cyan-300 mt-1">•</span>
                            <span>{stringValue(item, '暂无风险建议。')}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          );
        }

        function AppPanel({ profile }) {
          const structured = profile?.structured_result || {};
          const metrics = objectValue(structured.metrics);
          const evidence = objectValue(structured.evidence);
          const charts = arrayValue(profile?.charts);
          const appsChart = findChart(charts, 'Installed Apps');
          const coverageChart = findChart(charts, 'App Activity And Coverage');
          const proxyChart = findChart(charts, 'App Proxy Signals');
          const chartApps = arrayValue(arrayValue(appsChart?.series)[0]?.data);
          const apps = chartApps.length ? chartApps : arrayValue(evidence.installed_apps);
          const tags = arrayValue(structured.tags);
          const coreTagsRaw = arrayValue(evidence.core_tags);
          const coreTags = coreTagsRaw.length ? coreTagsRaw : tags;
          const timelineView = objectValue(evidence.timeline_view);
          const activeDays = numberValue(metrics.active_days_30d, chartValue(coverageChart, 0, 0));
          const installedCount = numberValue(metrics.installed_app_count, chartValue(coverageChart, 1, apps.length));
          const topCategoryRaw = stringValue(evidence.top_category, 'unknown');
          const topCategory = topCategoryRaw === 'unknown' ? '未知' : topCategoryRaw;
          const activityLevel = stringValue(structured.activity_level, 'unknown');
          const activityLabel = toSignalText(activityLevel);
          const multiLoanLevel = stringValue(metrics.multi_loan_risk_level, 'unknown');
          const multiLoanLabel = toSignalText(multiLoanLevel);
          const consumptionLevel = stringValue(metrics.prediction_consumption_level, stringValue(metrics.consumption_ability_level, 'unknown'));
          const financialMaturity = stringValue(metrics.prediction_financial_maturity, stringValue(metrics.financial_maturity_level, 'unknown'));
          const summary = stringValue(profile.summary, '暂无 App 画像结果');
          const installScore = Math.min(100, Math.max(10, installedCount * 20));
          const activityScore = Math.min(100, Math.max(12, activeDays * 3));
          const retentionScore = numberValue(metrics.mexico_app_signal_score, installedCount > 0 ? Math.min(88, 48 + activeDays) : 42);
          const concentrationScore = Math.max(18, chartValue(proxyChart, 1, apps.length > 0 ? Math.min(80, 40 + apps.length * 7) : 30));
          const mainPreferenceShare = Math.max(28, Math.min(55, Math.round(chartValue(proxyChart, 1, apps.length > 0 ? 28 + apps.length * 4 : 35))));
          const appInsights = [
            { label: '类别稳定度', value: Math.max(18, concentrationScore), color: 'bg-blue-500', risk: '偏好稳定', riskLevel: 'low' },
            { label: '活跃覆盖度', value: Math.max(12, activityScore), color: 'bg-cyan-500', risk: '近期活跃', riskLevel: 'safe' },
            { label: '留存置信度', value: Math.max(20, retentionScore), color: 'bg-indigo-500', risk: '留存信号', riskLevel: 'low' },
            { label: '标签完备度', value: coreTags.length ? Math.min(90, coreTags.length * 18) : 24, color: 'bg-purple-500', risk: coreTags.length ? '标签完整' : '待补全', riskLevel: coreTags.length ? 'safe' : 'mid' }
          ];

          const installDistribution = objectValue(metrics.install_time_distribution).hasOwnProperty('<=7d')
            ? objectValue(metrics.install_time_distribution)
            : objectValue(evidence.install_time_distribution);
          const installBuckets = [
            { key: '<=7d', label: '<=7d', color: 'bg-blue-500' },
            { key: '8-30d', label: '8-30d', color: 'bg-cyan-500' },
            { key: '31-90d', label: '31-90d', color: 'bg-indigo-500' },
            { key: '91-365d', label: '91-365d', color: 'bg-purple-500' },
            { key: '>365d', label: '>365d', color: 'bg-slate-500' },
            { key: 'unknown', label: '未知', color: 'bg-blue-400' }
          ];
          const installValues = installBuckets.map((item) => numberValue(installDistribution[item.key], 0));
          const maxInstallValue = Math.max(1, ...installValues);

          const latestInstallDate = stringValue(timelineView.latest_install_date, stringValue(evidence.latest_install_date, '未知日期'));
          const latestInstallApp = stringValue(timelineView.latest_install_app, stringValue(evidence.latest_install_app, '未知'));
          const timelineItems = [
            { time: latestInstallDate, title: '最近安装行为', sub: `最近安装应用：${latestInstallApp}`, icon: Smartphone, color: 'bg-blue-500' },
            { time: '分类聚合', title: '主偏好类别识别', sub: `主偏好类别：${topCategory}`, icon: Database, color: 'bg-cyan-500' },
            { time: '风险扫描', title: '借贷密度评估', sub: `借贷密度风险：${multiLoanLabel}`, icon: Search, color: 'bg-amber-500' },
            { time: '画像完成', title: '活跃度与标签生成', sub: `活跃等级：${activityLabel}`, icon: MousePointerClick, color: 'bg-slate-500', isLast: true }
          ];

          return (
            <div className="animate-in fade-in duration-500">
              <div className="flex items-center gap-3 mb-6 pb-4 border-b border-slate-100">
                <Smartphone className="w-8 h-8 text-blue-500" />
                <h2 className="text-2xl font-bold text-slate-800">技能 1：App画像 Agent</h2>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
                <div className="col-span-1 md:col-span-8 space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="bg-gradient-to-br from-blue-50 to-cyan-50 p-5 rounded-2xl border border-blue-100 flex items-center gap-4">
                      <div className="w-12 h-12 bg-blue-500 rounded-full flex items-center justify-center text-white shadow-lg shadow-blue-500/30">
                        <Smartphone className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-blue-600/80 font-medium mb-0.5">安装 App 数量</p>
                        <p className="text-2xl font-bold text-slate-800">{installedCount} <span className="text-sm font-normal text-slate-500">个</span></p>
                      </div>
                    </div>
                    <div className="bg-white p-5 rounded-2xl border border-slate-200 flex items-center gap-4 shadow-sm">
                      <div className="w-12 h-12 bg-cyan-100 rounded-full flex items-center justify-center text-cyan-600">
                        <Database className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-slate-500 font-medium mb-0.5">主偏好类别</p>
                        <p className="text-2xl font-bold text-slate-800">{topCategory}</p>
                      </div>
                    </div>
                    <div className="bg-white p-5 rounded-2xl border border-slate-200 flex items-center gap-4 shadow-sm">
                      <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center text-green-600">
                        <TrendingUp className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-slate-500 font-medium mb-0.5">活跃等级</p>
                        <p className="text-2xl font-bold text-slate-800">{activityLabel}</p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                    <h3 className="text-base font-bold text-slate-800 mb-6 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <PieChart className="w-5 h-5 text-slate-400" />
                        App 偏好分布与安装洞察
                      </div>
                      <span className="text-xs font-normal text-slate-500 bg-slate-100 px-2 py-1 rounded-md">规则引擎</span>
                    </h3>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                      <div className="flex flex-col items-center">
                        <div className="relative w-40 h-40 rounded-full flex items-center justify-center shadow-md mb-6" style={{ background: `conic-gradient(#3b82f6 0% ${mainPreferenceShare}%, #06b6d4 ${mainPreferenceShare}% ${mainPreferenceShare + 25}%, #6366f1 ${mainPreferenceShare + 25}% ${mainPreferenceShare + 40}%, #8b5cf6 ${mainPreferenceShare + 40}% 100%)` }}>
                          <div className="absolute inset-0 m-5 bg-white rounded-full flex flex-col items-center justify-center shadow-inner">
                            <span className="text-2xl font-bold text-slate-800">{mainPreferenceShare}%</span>
                            <span className="text-xs text-slate-500">主偏好占比</span>
                          </div>
                        </div>
                        <div className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm w-full pl-2">
                          <LegendDot color="bg-blue-500" label={`${topCategory} (${mainPreferenceShare}%)`} />
                          <LegendDot color="bg-cyan-500" label={`安装覆盖 (${Math.max(10, installScore)}%)`} />
                          <LegendDot color="bg-indigo-500" label={`留存信号 (${Math.max(10, Math.round(retentionScore / 2))}%)`} />
                          <LegendDot color="bg-purple-500" label={`标签完备 (${Math.max(10, coreTags.length ? coreTags.length * 10 : 12)}%)`} />
                        </div>
                      </div>

                      <div className="space-y-6 border-l border-slate-100 pl-6">
                        {appInsights.map((item) => (
                          <div key={item.label}>
                            <div className="flex justify-between items-end mb-2 gap-4">
                              <span className="text-sm font-medium text-slate-700">{item.label}</span>
                              <span className={riskBadgeClass(item.riskLevel)}>{item.risk}</span>
                            </div>
                            <div className="w-full bg-slate-100 rounded-full h-1.5 flex items-center">
                              <div className={`${item.color} h-1.5 rounded-full transition-all duration-1000`} style={{ width: `${item.value}%` }}></div>
                              <span className="text-xs text-slate-400 ml-3">{item.value}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                    <h3 className="text-base font-bold text-slate-800 mb-6 flex items-center gap-2">
                      <TrendingUp className="w-5 h-5 text-slate-400" />
                      安装时间分布
                    </h3>
                    <div className="space-y-4">
                      {installBuckets.map((bucket, index) => {
                        const value = installValues[index];
                        const width = value > 0 ? Math.max(8, Math.round((value / maxInstallValue) * 100)) : 0;
                        return (
                          <div key={bucket.key}>
                            <div className="flex items-center justify-between text-sm mb-1">
                              <span className="text-slate-600">{bucket.label}</span>
                              <span className="text-slate-700 font-semibold">{value}</span>
                            </div>
                            <div className="w-full bg-slate-100 rounded-full h-2">
                              <div className={`${bucket.color} h-2 rounded-full`} style={{ width: `${width}%` }}></div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </div>

                <div className="col-span-1 md:col-span-4 space-y-6">
                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm h-auto relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-20 h-20 bg-blue-50 rounded-bl-full z-0"></div>
                    <div className="relative z-10">
                      <div className="flex justify-between items-center mb-6">
                        <h3 className="text-base font-bold text-slate-800">App 画像轨迹</h3>
                        <span className="text-xs font-medium bg-slate-100 text-slate-600 px-2 py-1 rounded">今日</span>
                      </div>

                      <div className="mt-4">
                        {timelineItems.map((item, index) => (
                          <TimelineItem
                            key={`${item.time}-${index}`}
                            time={item.time}
                            title={item.title}
                            sub={item.sub}
                            icon={item.icon}
                            color={item.color}
                            isLast={Boolean(item.isLast)}
                          />
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="bg-gradient-to-br from-slate-800 to-slate-900 p-6 rounded-2xl shadow-lg relative overflow-hidden group">
                    <div className="absolute -right-4 -top-4 w-24 h-24 bg-blue-500/20 rounded-full blur-xl group-hover:bg-blue-500/30 transition-all"></div>
                    <BrainCircuit className="absolute -bottom-2 -right-2 w-20 h-20 text-slate-700/50" />

                    <h3 className="text-base font-bold text-white mb-5 relative z-10">下一步 App 预测</h3>

                    <div className="flex items-center justify-between bg-slate-800/80 p-4 rounded-xl border border-slate-700/50 mb-3 relative z-10 backdrop-blur-sm gap-4">
                      <div>
                        <p className="text-xs text-slate-400 mb-1">金融成熟度</p>
                        <p className="text-3xl font-bold text-cyan-400 flex items-center gap-1">
                          {toSignalText(financialMaturity)}
                          <TrendingUp className="w-5 h-5 text-cyan-400" />
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-xs text-slate-400 mb-1">消费能力</p>
                        <p className="text-lg font-bold text-white">{toSignalText(consumptionLevel)}</p>
                      </div>
                    </div>
                    <p className="text-xs text-slate-500 text-right relative z-10">{summary}</p>
                  </div>

                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                    <h3 className="text-base font-bold text-slate-800 mb-4">用户核心标签</h3>
                    <div className="flex flex-wrap gap-2">
                      {coreTags.length ? (
                        coreTags.map((tag) => (
                          <span key={tag} className="bg-blue-50 text-blue-600 px-3 py-1 rounded-full text-sm font-semibold">
                            {tag}
                          </span>
                        ))
                      ) : (
                        <span className="text-sm text-slate-400">暂无标签</span>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          );
        }

        function BehaviorPanel({ profile, uid }) {
          const structured = objectValue(profile?.structured_result);
          const evidence = objectValue(structured.evidence);
          const llmProfile = objectValue(evidence.llm_profile);
          const timelineSections = arrayValue(evidence.timeline_sections);
          const timelineInsights = arrayValue(evidence.timeline_insights);
          const globalInfo = objectValue(evidence.global_info);

          const firstIp = stringValue(globalInfo['网络IP'], '').split(',')[0]?.trim() || '未知';
          const totalEvents = timelineSections.reduce(
            (total, section) => total + arrayValue(section.events).length,
            0
          );
          const warningSections = timelineSections.filter((section) =>
            arrayValue(section.events).some((event) => Boolean(event?.is_warning))
          ).length;

          function normalizeTimeLabel(value) {
            if (!value) return '未标注时间';
            return String(value).replace(/^[[]/, '').replace(/]$/, '').trim() || '未标注时间';
          }

          function scrollToSection(sectionId) {
            const target = document.getElementById(sectionId);
            if (target) {
              target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
          }

          return (
            <div className="space-y-8 font-sans text-slate-800 animate-in fade-in duration-500">
              <header className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between rounded-[34px] border border-slate-200 bg-white p-7 shadow-sm md:p-10">
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center gap-4">
                    <span className="inline-flex items-center rounded-full bg-blue-600 px-4 py-1.5 text-xs font-bold uppercase tracking-wider text-white">
                      全链路行为画像
                    </span>
                    <span className="text-2xl font-bold text-slate-800">UID {stringValue(globalInfo['UID'], uid || '未知')}</span>
                    {stringValue(llmProfile.confidence, '') && (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-600 border border-emerald-200">
                        <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></span>
                        AI 置信度: {llmProfile.confidence}
                      </span>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-3 text-sm text-slate-500">
                    <span className="rounded-full bg-slate-50 border border-slate-200 px-4 py-1.5">
                      设备: {stringValue(globalInfo['手机机型'], '未知')}
                    </span>
                    <span className="rounded-full bg-slate-50 border border-slate-200 px-4 py-1.5">
                      系统: Android {stringValue(globalInfo['系统版本'], '未知')}
                    </span>
                    <span className="rounded-full bg-slate-50 border border-slate-200 px-4 py-1.5">
                      IP: {firstIp}
                    </span>
                  </div>
                </div>
                <div className="flex gap-6">
                  <div className="text-right">
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">页面节点</div>
                    <div className="mt-1 text-2xl font-bold text-slate-700">{timelineSections.length}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">交互动作</div>
                    <div className="mt-1 text-2xl font-bold text-slate-700">{totalEvents}</div>
                  </div>
                  <div className="text-right">
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">异常/风险</div>
                    <div className="mt-1 text-2xl font-bold text-red-500">{warningSections}</div>
                  </div>
                </div>
              </header>

              <section className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6 items-stretch">
                <article className="flex flex-col rounded-[28px] border border-slate-200 bg-white p-6 shadow-sm">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4">还款意愿</div>
                  <div className="flex items-baseline gap-3">
                    <span className="text-3xl font-bold text-slate-800">
                      {stringValue(objectValue(llmProfile.repayment_willingness).label, '未知')}
                    </span>
                    <span className="text-sm font-medium text-amber-500">
                      {stringValue(objectValue(llmProfile.repayment_willingness).score, 'N/A')}
                    </span>
                  </div>
                  <hr className="my-5 border-dashed border-slate-200" />
                  <p className="text-sm text-slate-500 leading-relaxed flex-1">
                    {stringValue(objectValue(llmProfile.repayment_willingness).logic_basis, '暂无判断依据')}
                  </p>
                </article>

                <article className="flex flex-col rounded-[28px] border border-slate-200 bg-white p-6 shadow-sm">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4">产品意愿</div>
                  <div className="flex flex-col gap-2">
                    <div className="flex justify-between items-center">
                      <span className="text-base font-semibold text-slate-700">提额意愿</span>
                      <span
                        className={`px-3 py-1 rounded-full text-xs font-bold ${
                          stringValue(objectValue(llmProfile.product_intent).upgrade_intent, '未知') === '高'
                            ? 'bg-blue-50 text-blue-600'
                            : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        {stringValue(objectValue(llmProfile.product_intent).upgrade_intent, '未知')}
                      </span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-base font-semibold text-slate-700">续贷意愿</span>
                      <span
                        className={`px-3 py-1 rounded-full text-xs font-bold ${
                          stringValue(objectValue(llmProfile.product_intent).reloan_intent, '未知') === '高'
                            ? 'bg-blue-50 text-blue-600'
                            : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        {stringValue(objectValue(llmProfile.product_intent).reloan_intent, '未知')}
                      </span>
                    </div>
                  </div>
                  <hr className="my-5 border-dashed border-slate-200" />
                  <p className="text-sm text-slate-500 leading-relaxed flex-1">
                    {stringValue(objectValue(llmProfile.product_intent).logic_basis, '暂无判断依据')}
                  </p>
                </article>

                <article className="flex flex-col rounded-[28px] border border-slate-200 bg-white p-6 shadow-sm relative overflow-hidden">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4">流失风险</div>
                  <div className="flex items-baseline gap-3">
                    <span
                      className={`text-3xl font-bold ${
                        stringValue(objectValue(llmProfile.churn_risk).level, '未知') === '高'
                          ? 'text-red-600'
                          : 'text-emerald-600'
                      }`}
                    >
                      {stringValue(objectValue(llmProfile.churn_risk).level, '未知')}
                    </span>
                    <span className="text-sm font-medium text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                      趋势{stringValue(objectValue(llmProfile.churn_risk).active_trend, '未知')}
                    </span>
                  </div>
                  {stringValue(objectValue(llmProfile.churn_risk).last_active_days_ago, '') && (
                    <div className="absolute top-6 right-6 text-xs font-semibold text-slate-400 flex items-center gap-1">
                      <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      {stringValue(objectValue(llmProfile.churn_risk).last_active_days_ago, '')}天前活跃
                    </div>
                  )}
                  <hr className="my-5 border-dashed border-slate-200" />
                  <p className="text-sm text-slate-500 leading-relaxed flex-1">
                    {stringValue(objectValue(llmProfile.churn_risk).last_active_context, '暂无判断依据')}
                  </p>
                </article>

                <article className="flex flex-col rounded-[28px] border border-slate-200 bg-white p-6 shadow-sm bg-gradient-to-br from-white to-slate-50">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4">最优触达策略</div>
                  <div className="space-y-3">
                    <div>
                      <div className="text-xs text-slate-400 mb-1">首选渠道</div>
                      <div className="text-xl font-bold text-blue-600">
                        {stringValue(objectValue(llmProfile.contact_preference).best_channel, '未知')}
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <div className="text-xs text-slate-400 mb-1">黄金时段</div>
                        <div className="text-sm font-semibold text-slate-700">
                          {stringValue(objectValue(llmProfile.contact_preference).best_time, '未知')}
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-slate-400 mb-1">Push打开率估算</div>
                        <div className="text-sm font-semibold text-slate-700">
                          {stringValue(objectValue(llmProfile.contact_preference).push_open_rate, 'N/A')}
                        </div>
                      </div>
                    </div>
                  </div>
                  <hr className="my-4 border-dashed border-slate-200" />
                  <p className="text-xs text-slate-400 leading-relaxed mt-auto">
                    基于用户底层埋点（弹窗交互、权限授权频率）综合推算。
                  </p>
                </article>
              </section>

              <section className="rounded-[32px] bg-blue-50/70 p-6 md:p-8 border border-blue-100/50 shadow-sm flex flex-col md:flex-row gap-6 items-start">
                <div className="shrink-0 flex items-center justify-center h-14 w-14 rounded-2xl bg-blue-600 text-white shadow-md">
                  <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                </div>
                <div className="flex-1">
                  <div>
                    <h3 className="text-lg font-bold text-slate-800">全景行为画像</h3>
                    <p className="mt-3 text-base text-slate-700 leading-8">
                      {stringValue(llmProfile.behavior_summary, stringValue(profile.summary, '暂无行为画像。'))}
                    </p>
                  </div>

                  <div className="mt-6 pt-6 border-t border-dashed border-blue-200/70">
                    <h3 className="text-lg font-bold text-slate-800">经营干预建议 (Next Action)</h3>
                    <p className="mt-3 text-base text-slate-700 leading-8 whitespace-pre-wrap">
                      {stringValue(llmProfile.business_advice, '暂无经营建议。')}
                    </p>
                  </div>
                  {timelineInsights.length > 0 && (
                    <p className="mt-4 text-xs text-slate-500">
                      Journey Insight: {stringValue(timelineInsights[0], '')}
                    </p>
                  )}
                </div>
              </section>

              <section className="grid grid-cols-1 gap-6 xl:grid-cols-[320px_1fr]">
                <aside className="rounded-[34px] border border-slate-200 bg-white p-6 shadow-sm xl:sticky xl:top-6 xl:max-h-[86vh] xl:overflow-y-auto">
                  <h3 className="text-base font-bold text-slate-800 mb-5">页面流转大纲</h3>
                  <div className="space-y-3">
                    {timelineSections.map((section) => (
                      <button
                        key={stringValue(section.id, '')}
                        type="button"
                        onClick={() => scrollToSection(stringValue(section.id, ''))}
                        className="w-full rounded-[20px] border border-slate-100 bg-slate-50 px-4 py-4 text-left transition hover:bg-blue-50 hover:border-blue-200 group"
                      >
                        <div className="flex items-center gap-2 text-sm font-bold text-slate-700 group-hover:text-blue-700">
                          <span className="h-2 w-2 rounded-full bg-blue-400"></span>
                          <span className="truncate">{stringValue(section.title, '未命名阶段')}</span>
                        </div>
                        <p className="mt-1.5 text-xs text-slate-400 pl-4">{arrayValue(section.events).length} 条事件</p>
                      </button>
                    ))}
                  </div>
                </aside>

                <main className="space-y-6">
                  {timelineSections.map((section) => (
                    <article
                      key={stringValue(section.id, '')}
                      id={stringValue(section.id, '')}
                      className="rounded-[34px] border border-slate-200 bg-white p-6 shadow-sm md:p-8"
                    >
                      <header className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between mb-6">
                        <div className="flex items-center gap-4">
                          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-xl font-bold text-blue-600">◎</div>
                          <div>
                            <p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">页面节点</p>
                            <h3 className="mt-1 text-xl font-bold tracking-tight text-slate-800">
                              {stringValue(section.title, '未命名阶段')}
                            </h3>
                          </div>
                        </div>
                        {stringValue(section.duration_hint, '') && (
                          <div className="rounded-full bg-amber-50 px-3 py-1.5 text-xs font-bold text-amber-600 border border-amber-200">
                            耗时提示: {stringValue(section.duration_hint, '')}
                          </div>
                        )}
                      </header>

                      <div className="relative pl-4 md:pl-6">
                        <div className="pointer-events-none absolute left-[7px] top-0 h-full border-l-2 border-dashed border-slate-100"></div>
                        {arrayValue(section.events).map((event, eventIndex) => (
                          <div key={`${stringValue(section.id, '')}-${eventIndex}`} className="relative mb-4 pl-6">
                            <span
                              className={`absolute left-[-5px] top-5 h-3.5 w-3.5 rounded-full border-2 border-white ${
                                event?.is_warning ? 'bg-red-500' : 'bg-blue-400'
                              }`}
                            ></span>
                            <div
                              className={`rounded-[20px] border border-slate-100 p-4 shadow-sm md:p-5 ${
                                event?.is_warning ? 'bg-red-50/40' : 'bg-slate-50'
                              }`}
                            >
                              <div className="flex flex-col gap-2 md:flex-row md:items-start md:gap-6">
                                <div className="w-full shrink-0 font-mono text-xs font-bold tracking-wider text-slate-400 md:w-36 mt-1">
                                  {normalizeTimeLabel(stringValue(event?.time, ''))}
                                </div>
                                <div className="flex-1">
                                  <p className={`text-base font-bold leading-7 ${event?.is_warning ? 'text-red-700' : 'text-slate-800'}`}>
                                    {stringValue(event?.action, '未标注动作')}
                                  </p>
                                  {stringValue(event?.note, '') && (
                                    <p className="mt-2 text-sm leading-6 text-slate-500">{stringValue(event?.note, '')}</p>
                                  )}
                                </div>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </article>
                  ))}
                </main>
              </section>
            </div>
          );
        }

        function CreditPanel({ profile }) {
          const [selectedRepayIndex, setSelectedRepayIndex] = useState(-1);
          const structured = objectValue(profile?.structured_result);
          const metrics = objectValue(structured.metrics);
          const evidence = objectValue(structured.evidence);
          const header = objectValue(evidence.profile_header);
          const llmProfile = objectValue(evidence.llm_credit_profile);
          const riskFlags = arrayValue(llmProfile.risk_flags).length ? arrayValue(llmProfile.risk_flags) : arrayValue(evidence.risk_flags);
          const tags = arrayValue(structured.tags);
          const radarScores = objectValue(evidence.radar_scores).hasOwnProperty('financial_maturity')
            ? objectValue(evidence.radar_scores)
            : objectValue(metrics.radar_scores);
          const repaymentTrack = arrayValue(evidence.repayment_timeline).length
            ? arrayValue(evidence.repayment_timeline).map((v) => numberValue(v, 0))
            : arrayValue(metrics.repayment_timeline).map((v) => numberValue(v, 0));
          const repaymentAmounts = arrayValue(evidence.repayment_amount_timeline).length
            ? arrayValue(evidence.repayment_amount_timeline).map((v) => numberValue(v, 0))
            : arrayValue(metrics.repayment_amount_timeline).map((v) => numberValue(v, 0));
          const repaymentNotes = arrayValue(evidence.repayment_amount_notes).length
            ? arrayValue(evidence.repayment_amount_notes).map((v) => stringValue(v, '该月无补充说明'))
            : arrayValue(metrics.repayment_amount_notes).map((v) => stringValue(v, '该月无补充说明'));

          const radarDimensions = [
            { key: 'financial_maturity', label: '金融成熟度' },
            { key: 'repayment_pressure_index', label: '还款压力指数' },
            { key: 'credit_stability', label: '信用稳定性' },
            { key: 'borrowing_urgency', label: '借贷饥渴度' },
            { key: 'credit_history_depth', label: '信用历史厚度' },
            { key: 'cash_tightness', label: '资金紧张程度' }
          ];
          const radarValues = radarDimensions.map((item) => Math.max(0, Math.min(100, numberValue(radarScores[item.key], 0))));
          const centerX = 150;
          const centerY = 135;
          const radius = 92;

          function radarPoint(value, index, count) {
            const angle = (-Math.PI / 2) + (index * 2 * Math.PI / count);
            const r = radius * (value / 100);
            return {
              x: centerX + r * Math.cos(angle),
              y: centerY + r * Math.sin(angle),
              labelX: centerX + (radius + 24) * Math.cos(angle),
              labelY: centerY + (radius + 24) * Math.sin(angle)
            };
          }

          const radarPolygon = radarValues
            .map((value, index) => {
              const point = radarPoint(value, index, radarDimensions.length);
              return `${point.x},${point.y}`;
            })
            .join(' ');

          const chartMax = Math.max(1, ...repaymentTrack);
          const creditSummary = stringValue(llmProfile.credit_summary, stringValue(profile.summary, '暂无征信总结。'));
          const confidence = stringValue(llmProfile.confidence, '低');
          const scoreValue = numberValue(metrics.score_value, 0);
          const debtTotal = numberValue(metrics.total_outstanding_debt_mxn, 0);
          const monthPay = numberValue(metrics.monthly_payment_estimate_mxn, 0);
          const oldestMonths = numberValue(metrics.oldest_account_age_months, 0);
          const inquiries12m = numberValue(metrics.inquiries_last_12_months, 0);
          const accountDetails = arrayValue(evidence.account_details);
          const months = Array.from({ length: 12 }, (_, index) => `${index + 1}月`);
          const trackValues = (repaymentTrack.length ? repaymentTrack : Array.from({ length: 12 }, () => 0)).slice(0, 12);
          const amountValues = (repaymentAmounts.length ? repaymentAmounts : Array.from({ length: 12 }, () => 0)).slice(0, 12);
          const amountNotes = (repaymentNotes.length ? repaymentNotes : Array.from({ length: 12 }, () => '该月无补充说明')).slice(0, 12);
          const amountMax = Math.max(1, ...amountValues);
          const maturityLevel = stringValue(objectValue(llmProfile.financial_maturity).level, '未知');
          const pressureLevel = stringValue(objectValue(llmProfile.debt_pressure).level, '未知');
          const stabilityLevel = stringValue(objectValue(llmProfile.credit_stability).level, '未知');
          const urgencyLevel = stringValue(objectValue(llmProfile.borrowing_urgency).level, '未知');

          return (
            <div className="animate-in fade-in duration-500 space-y-6">
              <div className="flex items-center gap-3 mb-2 pb-4 border-b border-slate-100">
                <CreditCard className="w-8 h-8 text-slate-600" />
                <h2 className="text-2xl font-bold text-slate-800">Skill 3：征信画像 Agent 分析报告</h2>
                <span className="ml-auto text-sm text-slate-500">数据源: Buró de Crédito (MX)</span>
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
                <section className="xl:col-span-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="text-sm text-slate-500 mb-3">BURÓ - MI SCORE 综合评分</div>
                  <div className="relative h-44">
                    <svg width="100%" height="100%" viewBox="0 0 320 180">
                      <path d="M 40 140 A 120 120 0 0 1 280 140" fill="none" stroke="#e2e8f0" strokeWidth="14" strokeLinecap="round" />
                      <path
                        d="M 40 140 A 120 120 0 0 1 280 140"
                        fill="none"
                        stroke="url(#creditGauge)"
                        strokeWidth="14"
                        strokeLinecap="round"
                        strokeDasharray={`${Math.max(10, Math.min(100, Math.round((scoreValue / 900) * 100)))} 999`}
                      />
                      <defs>
                        <linearGradient id="creditGauge" x1="0%" y1="0%" x2="100%" y2="0%">
                          <stop offset="0%" stopColor="#ef4444" />
                          <stop offset="55%" stopColor="#f59e0b" />
                          <stop offset="100%" stopColor="#22c55e" />
                        </linearGradient>
                      </defs>
                      <text x="160" y="108" textAnchor="middle" fontSize="58" fontWeight="700" fill="#1f2937">{scoreValue}</text>
                      <text x="160" y="136" textAnchor="middle" fontSize="16" fill="#64748b">/ 900 分</text>
                    </svg>
                  </div>
                  <div className="mt-2 text-sm text-slate-600">UID: {stringValue(header.uid, '未知')}</div>
                  <div className="mt-2 inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-sm font-semibold text-emerald-700">
                    置信度：{confidence}
                  </div>
                </section>

                <section className="xl:col-span-8 space-y-4">
                  <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
                    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                      <div className="text-sm text-slate-500">总负债 (MXN)</div>
                      <div className="mt-2 text-3xl font-bold text-slate-800">${debtTotal.toLocaleString('en-US')}</div>
                    </div>
                    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                      <div className="text-sm text-slate-500">月还款估算 (MXN)</div>
                      <div className="mt-2 text-3xl font-bold text-slate-800">${monthPay.toLocaleString('en-US')}</div>
                    </div>
                    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                      <div className="text-sm text-slate-500">最老账龄</div>
                      <div className="mt-2 text-3xl font-bold text-slate-800">{oldestMonths} <span className="text-lg font-medium text-slate-500">个月</span></div>
                    </div>
                    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                      <div className="text-sm text-slate-500">近12个月查询次数</div>
                      <div className="mt-2 text-3xl font-bold text-amber-600">{inquiries12m} 次</div>
                    </div>
                  </div>

                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                    <h3 className="text-lg font-bold text-slate-800 mb-4">四维征信评估模型 (4D Evaluation)</h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                      <ProgressRow
                        label="金融成熟度"
                        levelLabel={maturityLevel}
                        value={`${numberValue(radarScores.financial_maturity, 0)}%`}
                        widthPercent={numberValue(radarScores.financial_maturity, 0)}
                        barClass="bg-emerald-500"
                        note={stringValue(objectValue(llmProfile.financial_maturity).reasoning, `信用历史与账户结构综合评估为${maturityLevel}。`)}
                        levelClass="text-emerald-600"
                      />
                      <ProgressRow
                        label="信用稳定性"
                        levelLabel={stabilityLevel}
                        value={`${numberValue(radarScores.credit_stability, 0)}%`}
                        widthPercent={numberValue(radarScores.credit_stability, 0)}
                        barClass="bg-blue-500"
                        note={stringValue(objectValue(llmProfile.credit_stability).reasoning, `根据逾期和履约状态评估，当前稳定性为${stabilityLevel}。`)}
                        levelClass="text-blue-600"
                      />
                      <ProgressRow
                        label="负债压力评估"
                        levelLabel={pressureLevel}
                        value={`${numberValue(radarScores.repayment_pressure_index, 0)}%`}
                        widthPercent={numberValue(radarScores.repayment_pressure_index, 0)}
                        barClass="bg-amber-500"
                        note={stringValue(objectValue(llmProfile.debt_pressure).reasoning, `结合负债规模、月还款与利用率，当前压力为${pressureLevel}。`)}
                        levelClass="text-amber-600"
                      />
                      <ProgressRow
                        label="借贷饥渴度"
                        levelLabel={urgencyLevel}
                        value={`${numberValue(radarScores.borrowing_urgency, 0)}%`}
                        widthPercent={numberValue(radarScores.borrowing_urgency, 0)}
                        barClass="bg-red-500"
                        note={stringValue(objectValue(llmProfile.borrowing_urgency).reasoning, `近3/6个月查询频次综合判断为${urgencyLevel}。`)}
                        levelClass="text-red-600"
                      />
                    </div>
                  </div>
                </section>
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
                <section className="xl:col-span-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-lg font-bold text-slate-800 mb-3">近12个月还款轨迹</h3>
                  <div className="mb-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600 leading-5">
                    图例说明：每个月柱状值展示“当月识别到的还款金额（MXN）”。金额越高，柱体越高；若无记录显示 0。
                    鼠标悬停可看简要说明，点击单月卡片可在下方查看白话解析。
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    {amountValues.map((value, index) => {
                      const height = Math.max(8, Math.round((numberValue(value, 0) / amountMax) * 90));
                      const noteText = stringValue(amountNotes[index], '该月无补充说明');
                      const isSelected = selectedRepayIndex === index;
                      return (
                        <button
                          type="button"
                          key={`m-${index}`}
                          title={noteText}
                          onClick={() => setSelectedRepayIndex(isSelected ? -1 : index)}
                          className={`rounded-xl border p-2 text-left transition ${
                            isSelected ? 'border-blue-300 bg-blue-50/50' : 'border-slate-100 bg-slate-50 hover:border-blue-200'
                          }`}
                        >
                          <div className="text-[11px] text-slate-500 mb-2">{months[index]}</div>
                          <div className="h-16 rounded bg-slate-200/80 flex items-end overflow-hidden">
                            <div className="w-full bg-emerald-500 rounded" style={{ height: `${height}%` }}></div>
                          </div>
                          <div className="mt-1.5 text-xs font-semibold text-slate-700">${numberValue(value, 0).toLocaleString('en-US')}</div>
                        </button>
                      );
                    })}
                  </div>
                  {selectedRepayIndex >= 0 && selectedRepayIndex < amountNotes.length && (
                    <div className="mt-3 rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-xs leading-5 text-blue-800">
                      <div className="font-semibold mb-1">{months[selectedRepayIndex]} 解析</div>
                      <div>{stringValue(amountNotes[selectedRepayIndex], '该月无补充说明')}</div>
                    </div>
                  )}
                </section>

                <section className="xl:col-span-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-lg font-bold text-slate-800 mb-4">活跃账户解析摘要 (Active Accounts)</h3>
                  <div className="space-y-3">
                    {(accountDetails.length ? accountDetails : []).slice(0, 6).map((item, index) => {
                      const institution = stringValue(item.institution, `账户 ${index + 1}`);
                      const accountType = stringValue(item.type, '未知类型');
                      const accountTypeLabel = normalizeCreditAccountType(accountType);
                      const ageMonths = numberValue(item.account_age_months, 0);
                      const status = stringValue(item.payment_status, '未知');
                      const balance = numberValue(item.current_balance_mxn, 0);
                      const limit = numberValue(item.credit_limit_mxn, numberValue(item.original_amount_mxn, 0));
                      const utilText = stringValue(item.utilization_rate, limit > 0 ? `${Math.min(100, Math.round((balance / limit) * 100))}%` : '未知');
                      const utilValue = parsePercent(utilText);
                      const utilRiskText = utilValue >= 80 ? '使用率偏高' : utilValue >= 60 ? '使用率中等偏高' : '使用率可控';
                      const loanOrCreditText = /CC|TC|CARD|信用卡/i.test(accountType) ? '信用卡' : '贷款';
                      const amountLabel = limit > 0 ? `授信额度` : '初始借款';
                      const amountValue = limit > 0 ? limit : balance;
                      const resolvedUtilText = utilText === 'N/A' && amountValue > 0 && balance > 0 ? '100%(按余额估算)' : utilText;
                      return (
                        <div key={`${institution}-${index}`} className="rounded-2xl border border-slate-100 bg-slate-50 px-5 py-4 flex items-center justify-between gap-4">
                          <div className="min-w-0">
                            <div className="font-bold text-2xl leading-tight text-slate-800 truncate">{institution} <span className="text-slate-500 text-lg font-medium">({loanOrCreditText} {ageMonths}个月)</span></div>
                            <div className="text-[26px] font-semibold text-slate-700 mt-1">
                              {amountLabel}: ${amountValue.toLocaleString('en-US')} | 当前余额: ${balance.toLocaleString('en-US')}
                            </div>
                            <div className="text-sm text-slate-500 mt-1">账户类型: {accountTypeLabel} | 借款解析: {utilRiskText}</div>
                          </div>
                          <div className="shrink-0 text-right">
                            <span className={`inline-flex text-xs font-bold px-3 py-1 rounded-full border ${
                              /正常|good|ok|v/i.test(status) ? 'bg-emerald-50 text-emerald-600 border-emerald-200' : 'bg-amber-50 text-amber-600 border-amber-200'
                            }`}>
                              状态{status.includes('状态') ? '' : ''}{status}
                            </span>
                            <div className={`mt-2 text-lg font-bold ${utilValue >= 80 ? 'text-amber-600' : 'text-slate-700'}`}>
                              使用率: {resolvedUtilText}
                            </div>
                          </div>
                        </div>
                      );
                    })}
                    {!accountDetails.length && (
                      <div className="text-sm text-slate-400">暂无账户明细数据</div>
                    )}
                  </div>
                </section>
              </div>

              <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center justify-between gap-4 mb-4">
                  <h3 className="text-xl font-bold text-slate-800">征信画像判断（LLM 输出）</h3>
                  <span className="text-xs font-semibold px-3 py-1 rounded-full bg-emerald-50 text-emerald-600 border border-emerald-200">
                    置信度: {confidence}
                  </span>
                </div>
                <p className="text-slate-700 leading-8 whitespace-pre-wrap">{creditSummary}</p>
                <div className="mt-4">
                  <div className="text-sm font-semibold text-slate-700 mb-2">用户标签</div>
                  <div className="flex flex-wrap gap-2">
                    {tags.length ? tags.slice(0, 10).map((tag) => (
                      <span key={tag} className="px-3 py-1 rounded-full text-sm font-semibold bg-blue-50 text-blue-700 border border-blue-100">{tag}</span>
                    )) : <span className="text-sm text-slate-400">暂无标签</span>}
                  </div>
                </div>
                <div className="mt-5 rounded-xl border border-slate-100 bg-slate-50 p-3 overflow-x-auto">
                  <svg width="320" height="280" viewBox="0 0 320 280">
                    {[20, 40, 60, 80, 100].map((tick) => {
                      const ring = radarDimensions
                        .map((_, index) => {
                          const p = radarPoint(tick, index, radarDimensions.length);
                          return `${p.x},${p.y}`;
                        })
                        .join(' ');
                      return <polygon key={tick} points={ring} fill="none" stroke="#dbeafe" strokeWidth="1" />;
                    })}
                    {radarDimensions.map((item, index) => {
                      const end = radarPoint(100, index, radarDimensions.length);
                      return (
                        <g key={item.key}>
                          <line x1={centerX} y1={centerY} x2={end.x} y2={end.y} stroke="#cbd5e1" strokeWidth="1" />
                          <text x={end.labelX} y={end.labelY} fill="#475569" fontSize="11" textAnchor="middle">{item.label}</text>
                        </g>
                      );
                    })}
                    <polygon points={radarPolygon} fill="rgba(59,130,246,0.25)" stroke="#2563eb" strokeWidth="2" />
                    {radarValues.map((value, index) => {
                      const p = radarPoint(value, index, radarDimensions.length);
                      return <circle key={`${index}-${value}`} cx={p.x} cy={p.y} r="3" fill="#1d4ed8" />;
                    })}
                  </svg>
                </div>
                <div className="mt-5">
                  <div className="text-sm font-semibold text-slate-700 mb-2">风险提示</div>
                  <div className="flex flex-wrap gap-2">
                    {(riskFlags.length ? riskFlags : ['暂无风险提示']).map((flag) => (
                      <span key={flag} className="px-3 py-1 rounded-full text-xs font-medium bg-red-50 text-red-600 border border-red-100">{flag}</span>
                    ))}
                  </div>
                </div>
              </section>
            </div>
          );
        }

        function InfoRow({ label, value, valueClass }) {
          return (
            <li className="bg-white p-3 rounded shadow-sm border border-slate-100 flex justify-between gap-3">
              <span className="text-slate-600">{label}</span>
              <span className={`font-semibold text-right ${valueClass}`}>{value}</span>
            </li>
          );
        }

        function ProgressRow({ label, levelLabel = '', value, widthPercent = 0, barClass, note = '', levelClass = 'text-slate-700' }) {
          const safeWidth = Math.max(0, Math.min(100, numberValue(widthPercent, 0)));
          return (
            <div className="space-y-1.5">
              <div className="flex justify-between text-sm text-slate-700">
                <span className="font-semibold">{label}</span>
                <span className={`font-bold ${levelClass}`}>{levelLabel}</span>
              </div>
              <div className="w-full bg-slate-200 rounded-full h-2">
                <div className={`${barClass} h-2 rounded-full`} style={{ width: `${safeWidth}%` }}></div>
              </div>
              <div className="flex justify-between gap-3 text-xs text-slate-500">
                <span className="leading-5">{note}</span>
                <span className="font-semibold text-slate-700 shrink-0">{value}</span>
              </div>
            </div>
          );
        }

        function LegendDot({ color, label }) {
          return (
            <div className="flex items-center gap-2">
              <div className={`w-3 h-3 rounded-full ${color}`}></div>
              <span className="text-slate-600">{label}</span>
            </div>
          );
        }

        function TimelineItem({ time, title, sub, icon: Icon, color, isLast }) {
          return (
            <div className="relative pl-8 pb-8">
              {!isLast && <div className="absolute left-3.5 top-8 bottom-0 w-0.5 bg-slate-200"></div>}
              <div className={`absolute left-0 top-1 w-7 h-7 rounded-full flex items-center justify-center text-white shadow-md ${color} ring-4 ring-white`}>
                <Icon className="w-3.5 h-3.5" />
              </div>
              <div>
                <div className="flex items-center gap-3 mb-1">
                  <span className="text-sm font-bold text-slate-700">{time}</span>
                  <span className="text-sm font-medium text-slate-800">{title}</span>
                </div>
                {sub && <p className="text-xs text-slate-500 bg-slate-50 p-2 rounded-md border border-slate-100 inline-block mt-1">{sub}</p>}
              </div>
            </div>
          );
        }

        function normalizeAnalysisResult(result, fallbackUid) {
          return {
            uid: stringValue(result?.uid, fallbackUid),
            app_profile: normalizeAgentOutput(result?.app_profile, '暂无 App 画像结果'),
            behavior_profile: normalizeAgentOutput(result?.behavior_profile, '暂无行为画像结果'),
            credit_profile: normalizeAgentOutput(result?.credit_profile, '暂无征信画像结果'),
            comprehensive_profile: normalizeAgentOutput(result?.comprehensive_profile, '暂无综合画像结果')
          };
        }

        function normalizeAgentOutput(agentOutput, fallbackSummary) {
          const safeOutput = agentOutput || {};
          return {
            summary: stringValue(safeOutput.summary, fallbackSummary),
            structured_result: objectValue(safeOutput.structured_result),
            charts: arrayValue(safeOutput.charts),
            report_markdown: stringValue(safeOutput.report_markdown, '')
          };
        }

        function buildEmptyAgentOutput(summary) {
          return {
            summary,
            structured_result: {},
            charts: [],
            report_markdown: ''
          };
        }

        function objectValue(value) {
          return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
        }

        function arrayValue(value) {
          return Array.isArray(value) ? value : [];
        }

        function stringValue(value, fallback = '') {
          return typeof value === 'string' && value.trim() ? value : fallback;
        }

        function numberValue(value, fallback = 0) {
          return typeof value === 'number' && !Number.isNaN(value) ? value : fallback;
        }

        function findChart(charts, title) {
          return arrayValue(charts).find((chart) => stringValue(chart?.title) === title) || null;
        }

        function sleep(ms) {
          return new Promise((resolve) => setTimeout(resolve, ms));
        }

        function parsePercent(value) {
          const text = stringValue(value, '').replace('%', '').trim();
          const num = Number(text);
          return Number.isFinite(num) ? num : 0;
        }

        function normalizeCreditAccountType(typeCode) {
          const code = stringValue(typeCode, '').toUpperCase();
          const map = {
            'CC': '信用卡',
            'TC': '信用卡',
            'TDC': '信用卡',
            'M': '消费贷款',
            'PL': '个人贷款',
            'AUTO': '车贷',
            'HOME': '房贷'
          };
          return map[code] || stringValue(typeCode, '未知类型');
        }

        function chartSeriesData(chart, seriesIndex = 0) {
          const series = arrayValue(chart?.series)[seriesIndex];
          return arrayValue(series?.data).map((value) => numberValue(value));
        }

        function chartValue(chart, index, fallback = 0) {
          const data = chartSeriesData(chart);
          return typeof data[index] === 'number' && !Number.isNaN(data[index]) ? data[index] : fallback;
        }

        function chartMetaLevels(chart) {
          return objectValue(objectValue(chart?.meta).levels);
        }

        function levelWidthClass(level) {
          const mapping = {
            low: 'w-1/3',
            medium_low: 'w-2/5',
            medium: 'w-2/3',
            medium_high: 'w-4/5',
            high: 'w-full',
            unknown: 'w-1/4'
          };
          return mapping[stringValue(level, 'unknown')] || mapping.unknown;
        }

        function scoreBandWidthClass(scoreBand) {
          const mapping = {
            a: 'w-full',
            b: 'w-4/5',
            c: 'w-3/5',
            d: 'w-2/5'
          };
          return mapping[stringValue(scoreBand, '').toLowerCase()] || 'w-1/4';
        }

        function repaymentWidthClass(status) {
          const mapping = {
            stable: 'w-full',
            normal: 'w-2/3',
            watchlist: 'w-1/3'
          };
          return mapping[stringValue(status, '').toLowerCase()] || 'w-1/4';
        }

        function formatCurrency(value) {
          const safeValue = numberValue(value, 0);
          return `${safeValue.toLocaleString('en-US')}`;
        }

        function riskBadgeClass(riskLevel) {
          const mapping = {
            high: 'text-[11px] font-medium px-2 py-0.5 rounded-full border bg-red-50 text-red-600 border-red-200',
            mid: 'text-[11px] font-medium px-2 py-0.5 rounded-full border bg-amber-50 text-amber-600 border-amber-200',
            low: 'text-[11px] font-medium px-2 py-0.5 rounded-full border bg-blue-50 text-blue-600 border-blue-200',
            safe: 'text-[11px] font-medium px-2 py-0.5 rounded-full border bg-slate-50 text-slate-500 border-slate-200'
          };
          return mapping[riskLevel] || mapping.safe;
        }

        function toRiskLabel(riskLevel) {
          const mapping = {
            low: '低风险稳健用户',
            medium: '中风险观察用户',
            high: '高风险重点关注用户'
          };
          return mapping[riskLevel] || '待补充评估';
        }

        function toSignalText(level) {
          const value = stringValue(level, 'unknown').toLowerCase();
          const mapping = {
            low: '低',
            medium_low: '中低',
            medium: '中',
            medium_high: '中高',
            high: '高',
            banked: '已银行化',
            semi_banked: '半银行化',
            thin_file_or_cash: '薄档/现金型',
            unknown: '未知'
          };
          return mapping[value] || stringValue(level, '未知');
        }

        const root = createRoot(document.getElementById('root'));
        root.render(<App />);
    </script>
</body>
</html>
"""

LIVE_FRONTEND_HTML = (
    LIVE_FRONTEND_HTML.replace("__UID_TRANSITION_STEP_DURATION_MS__", str(UID_TRANSITION_STEP_DURATION_MS))
    .replace("__UID_TRANSITION_TEXTS__", json.dumps(UID_TRANSITION_TEXTS, ensure_ascii=False))
)
