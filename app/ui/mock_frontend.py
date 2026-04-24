"""Mock frontend template for the homepage and dashboard UI.

This module keeps the HTML template out of `app/main.py` so the FastAPI entry
point stays small and easy to read. The page intentionally uses mock data only
for now and does not call the real backend analysis endpoints yet.
"""


MOCK_FRONTEND_HTML = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>多 Agent 用户画像分析平台</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <script type="importmap">
      {
        "imports": {
          "react": "https://esm.sh/react@18.2.0",
          "react-dom/client": "https://esm.sh/react-dom@18.2.0/client",
          "lucide-react": "https://esm.sh/lucide-react@0.292.0?deps=react@18.2.0"
        }
      }
    </script>
</head>
<body class="bg-slate-50">
    <div id="root"></div>

    <script type="text/babel" data-type="module">
        import React, { useEffect, useMemo, useState } from 'react';
        import { createRoot } from 'react-dom/client';
        import {
          Activity, Bot, BrainCircuit, ChevronRight, CreditCard, Database,
          MousePointerClick, Network, PieChart, Search, ShieldCheck,
          ShoppingCart, Smartphone, Target, TrendingUp
        } from 'lucide-react';

        const MOCK_RESULTS = {
          uid: 'user_001',
          app_profile: {
            summary: '用户近 30 天 App 活跃度高，核心兴趣集中在生活消费类应用。',
            structured_result: {
              activity_level: 'high',
              evidence: {
                installed_apps: ['wechat', 'alipay', 'taobao', 'douyin'],
                top_category: 'lifestyle',
                active_days_30d: 26
              },
              metrics: {
                installed_app_count: 4,
                active_days_30d: 26
              },
              tags: ['lifestyle-focused', 'heavy-app-user', 'high-retention']
            },
            charts: [
              {
                title: 'App 活跃天数',
                series: [{ name: 'days', data: [26] }]
              }
            ],
            report_markdown: '## App Profile\\n\\n- 活跃度高\\n- 偏好生活消费类应用'
          },
          behavior_profile: {
            summary: '用户会话时长较深，近 30 天登录行为稳定。',
            structured_result: {
              engagement_level: 'deep',
              evidence: {
                avg_session_minutes: 52,
                login_days_30d: 27,
                purchase_preference: 'premium_quality'
              },
              metrics: {
                avg_session_minutes: 52,
                login_days_30d: 27
              },
              tags: ['premium-quality', 'deep-engagement', 'high-attention']
            },
            charts: [
              {
                title: '行为指标',
                series: [{ name: 'behavior', data: [52, 27] }]
              }
            ],
            report_markdown: '## Behavior Profile\\n\\n- 会话时长深\\n- 登录稳定'
          },
          credit_profile: {
            summary: '用户信用等级 A，履约稳定，整体风险低。',
            structured_result: {
              evidence: {
                credit_score_band: 'A',
                repayment_status: 'stable',
                risk_level: 'low'
              },
              metrics: {
                credit_score_band: 'A',
                repayment_status: 'stable',
                risk_level: 'low'
              },
              tags: ['risk-low', 'credit-a']
            },
            charts: [
              {
                title: '信用风险',
                series: [{ name: 'risk', data: [1] }]
              }
            ],
            report_markdown: '## Credit Profile\\n\\n- 风险低\\n- 履约稳定'
          },
          comprehensive_profile: {
            summary: '综合判断：该用户属于高活跃、稳健消费、低风险画像。',
            structured_result: {
              persona: 'lifestyle oriented premium-quality user (low risk)',
              metrics: {
                risk_level: 'low',
                chart_count: 4
              },
              tags: [
                'credit-a',
                'deep-engagement',
                'heavy-app-user',
                'high-retention',
                'lifestyle-focused',
                'premium-quality',
                'risk-low'
              ]
            },
            charts: [
              {
                title: '综合画像强度',
                series: [{ name: 'overview', data: [3, 4, 5] }]
              }
            ],
            report_markdown: '## Comprehensive Profile\\n\\n- 高活跃\\n- 稳健消费\\n- 低风险'
          }
        };

        const LOADING_TEXTS = [
          '正在唤醒多 Agent 画像系统...',
          'App 画像 Agent：正在整理安装列表与分类标签...',
          '行为画像 Agent：正在分析活跃度与会话时长...',
          '信用画像 Agent：正在解析信用等级与风险状态...',
          '综合画像 Agent：正在汇总多维结果...'
        ];

        function App() {
          const [view, setView] = useState('home');
          const [uid, setUid] = useState('user_001');
          const [activeTab, setActiveTab] = useState('comprehensive');
          const [loadingIndex, setLoadingIndex] = useState(0);

          useEffect(() => {
            if (view !== 'loading') {
              return undefined;
            }

            setLoadingIndex(0);
            const intervalId = window.setInterval(() => {
              setLoadingIndex((current) => {
                if (current >= LOADING_TEXTS.length - 1) {
                  window.clearInterval(intervalId);
                  window.setTimeout(() => setView('dashboard'), 250);
                  return current;
                }
                return current + 1;
              });
            }, 850);

            return () => window.clearInterval(intervalId);
          }, [view]);

          const selectedResult = useMemo(() => ({
            ...MOCK_RESULTS,
            uid: uid || 'user_001'
          }), [uid]);

          const handleStart = () => {
            if (!uid.trim()) {
              window.alert('请输入 UID');
              return;
            }
            setView('loading');
          };

          if (view === 'home') {
            return <HomeView uid={uid} setUid={setUid} onStart={handleStart} />;
          }

          if (view === 'loading') {
            return <LoadingView text={LOADING_TEXTS[loadingIndex]} />;
          }

          return (
            <DashboardView
              uid={uid}
              activeTab={activeTab}
              setActiveTab={setActiveTab}
              result={selectedResult}
              onBack={() => setView('home')}
            />
          );
        }

        function HomeView({ uid, setUid, onStart }) {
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
                  <span className="text-sm text-slate-600">MVP Mock UI Preview</span>
                </div>
                <h1 className="text-4xl md:text-5xl font-bold text-slate-800 mb-4 tracking-wide flex items-center gap-3 text-center">
                  <BrainCircuit className="w-10 h-10 text-blue-600" />
                  多 Agent 用户画像分析平台
                </h1>
                <p className="text-slate-500 text-center max-w-2xl mb-12 text-lg leading-8">
                  先完成主页、加载态和结果页的交互预览。当前页面使用 mock 数据渲染，
                  保留旧版视觉风格与四个 tab 结构。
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
                    placeholder="请输入用户 UID 进入多维画像分析..."
                    value={uid}
                    onChange={(event) => setUid(event.target.value)}
                    onKeyDown={(event) => event.key === 'Enter' && onStart()}
                  />
                  <button
                    onClick={onStart}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3 rounded-full font-medium transition-colors flex items-center gap-2"
                  >
                    开始分析
                    <ChevronRight className="w-5 h-5" />
                  </button>
                </div>
              </div>
            </div>
          );
        }

        function LoadingView({ text }) {
          return (
            <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center text-white relative overflow-hidden">
              <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,_rgba(59,130,246,0.18),_transparent_45%),radial-gradient(circle_at_bottom,_rgba(168,85,247,0.16),_transparent_35%)]" />
              <div className="relative w-32 h-32 mb-8 flex items-center justify-center">
                <div className="absolute inset-0 border-4 border-blue-500/30 rounded-full" />
                <div className="absolute inset-0 border-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
                <BrainCircuit className="w-12 h-12 text-blue-400 animate-pulse" />
              </div>
              <h2 className="text-2xl font-semibold mb-4 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-indigo-400">
                AI 智能体矩阵运算中
              </h2>
              <p className="text-slate-400 text-lg transition-all duration-300">{text}</p>
            </div>
          );
        }

        function DashboardView({ activeTab, setActiveTab, uid, result, onBack }) {
          const tabs = [
            { id: 'comprehensive', title: '综合画像', sub: 'Comprehensive', icon: Network, bg: 'from-amber-400 to-fuchsia-600', shadow: 'shadow-fuchsia-500/30' },
            { id: 'app', title: 'App画像', sub: 'App Usage', icon: Smartphone, bg: 'from-cyan-400 to-blue-600', shadow: 'shadow-blue-500/30' },
            { id: 'behavior', title: '行为画像', sub: 'Behavioral', icon: Activity, bg: 'from-orange-400 to-red-500', shadow: 'shadow-red-500/30' },
            { id: 'credit', title: '信用画像', sub: 'Credit Report', icon: CreditCard, bg: 'from-slate-500 to-slate-700', shadow: 'shadow-slate-500/30' }
          ];

          return (
            <div className="min-h-screen bg-slate-50 flex flex-col">
              <header className="bg-white/95 backdrop-blur border-b border-slate-200 px-6 py-4 flex items-center justify-between sticky top-0 z-50">
                <div className="flex items-center gap-3">
                  <button onClick={onBack} className="p-2 hover:bg-slate-100 rounded-full text-slate-500 transition-colors">
                    <ChevronRight className="w-6 h-6 rotate-180" />
                  </button>
                  <div className="w-10 h-10 bg-blue-600 rounded-full flex items-center justify-center">
                    <Bot className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <h1 className="text-xl font-bold text-slate-800">Multi-Agent Profiling System</h1>
                    <p className="text-xs text-slate-500">当前用户 UID: {uid}</p>
                  </div>
                </div>
                <div className="hidden md:flex items-center gap-4">
                  <span className="text-sm text-slate-500">
                    当前模式:
                    <span className="font-semibold text-slate-700 bg-slate-100 px-2 py-1 rounded ml-2">mock-preview</span>
                  </span>
                  <span className="text-sm text-slate-500">
                    四类画像结果:
                    <span className="text-blue-600 font-semibold ml-2">ready</span>
                  </span>
                </div>
              </header>

              <main className="flex-1 max-w-7xl w-full mx-auto p-6 flex flex-col gap-6">
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                  {tabs.map((tab) => {
                    const isActive = activeTab === tab.id;
                    const Icon = tab.icon;
                    return (
                      <button
                        key={tab.id}
                        onClick={() => setActiveTab(tab.id)}
                        className={`relative overflow-hidden rounded-xl p-5 text-left transition-all duration-300 transform ${isActive ? `scale-[1.02] shadow-xl ${tab.shadow} ring-2 ring-white ring-offset-2` : 'hover:scale-[1.01] shadow-md hover:shadow-lg opacity-85 hover:opacity-100'} bg-gradient-to-br ${tab.bg}`}
                      >
                        <div className="relative z-10 flex justify-between items-start">
                          <div>
                            <h3 className="text-xl font-bold text-white mb-1">{tab.title}</h3>
                            <p className="text-xs text-white/80 uppercase tracking-wider">{tab.sub}</p>
                          </div>
                          <Icon className={`w-8 h-8 text-white ${isActive ? 'animate-pulse' : 'opacity-70'}`} />
                        </div>
                        <div className="absolute -bottom-6 -right-6 w-24 h-24 bg-white opacity-10 rounded-full blur-xl" />
                        <div className="absolute top-0 right-0 w-full h-full bg-gradient-to-t from-black/20 to-transparent pointer-events-none" />
                      </button>
                    );
                  })}
                </div>

                <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-8 min-h-[560px]">
                  {activeTab === 'comprehensive' && <ComprehensivePanel profile={result.comprehensive_profile} />}
                  {activeTab === 'app' && <AppPanel profile={result.app_profile} />}
                  {activeTab === 'behavior' && <BehaviorPanel profile={result.behavior_profile} />}
                  {activeTab === 'credit' && <CreditPanel profile={result.credit_profile} />}
                </div>
              </main>
            </div>
          );
        }

        function ComprehensivePanel({ profile }) {
          const tags = profile.structured_result.tags || [];
          return (
            <div className="animate-in fade-in duration-500">
              <div className="flex items-center gap-3 mb-8 pb-4 border-b border-slate-100">
                <Network className="w-8 h-8 text-fuchsia-600" />
                <h2 className="text-2xl font-bold text-slate-800">Skill 4: 综合画像 Agent 结论</h2>
              </div>
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
                <div className="xl:col-span-2 bg-slate-50 rounded-xl p-6 border border-slate-200 flex flex-col items-center justify-center min-h-[320px]">
                  <div className="text-center mb-6 text-slate-500">整合三维画像 → 用户标签体系</div>
                  <div className="relative w-full max-w-md h-64">
                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-24 h-24 bg-fuchsia-100 rounded-full flex items-center justify-center border-4 border-fuchsia-500 z-10 shadow-lg">
                      <span className="font-bold text-fuchsia-700">综合判定</span>
                    </div>
                    <div className="absolute top-4 left-4 w-20 h-20 bg-blue-50 rounded-full flex items-center justify-center border-2 border-blue-400">
                      <span className="text-xs font-semibold text-blue-700">App 偏好</span>
                    </div>
                    <div className="absolute bottom-4 left-1/4 w-20 h-20 bg-orange-50 rounded-full flex items-center justify-center border-2 border-orange-400">
                      <span className="text-xs font-semibold text-orange-700">行为活跃</span>
                    </div>
                    <div className="absolute top-12 right-8 w-20 h-20 bg-slate-100 rounded-full flex items-center justify-center border-2 border-slate-500">
                      <span className="text-xs font-semibold text-slate-700">信用状态</span>
                    </div>
                    <svg className="absolute inset-0 w-full h-full">
                      <line x1="20%" y1="20%" x2="50%" y2="50%" stroke="#cbd5e1" strokeWidth="2" strokeDasharray="4" />
                      <line x1="30%" y1="80%" x2="50%" y2="50%" stroke="#cbd5e1" strokeWidth="2" strokeDasharray="4" />
                      <line x1="80%" y1="30%" x2="50%" y2="50%" stroke="#cbd5e1" strokeWidth="2" strokeDasharray="4" />
                    </svg>
                  </div>
                </div>
                <div className="space-y-4">
                  <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
                    <h3 className="text-lg font-bold text-slate-800 mb-3 flex items-center gap-2">
                      <ShieldCheck className="w-5 h-5 text-green-500" />
                      用户核心标签
                    </h3>
                    <div className="flex flex-wrap gap-2">
                      {tags.map((tag) => (
                        <span key={tag} className="bg-purple-100 text-purple-700 px-3 py-1 rounded-full text-sm font-medium">
                          {tag}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="bg-slate-800 rounded-xl p-5 shadow-sm text-slate-300 font-mono text-xs overflow-hidden h-56 relative">
                    <div className="absolute top-0 right-0 bg-slate-700 px-2 py-1 text-slate-400 rounded-bl-lg">LLM Style Output</div>
                    <p className="mt-6 text-green-400">&gt; 综合分析完成。</p>
                    <p className="mt-2">&gt; {profile.summary}</p>
                    <p className="mt-2">&gt; Persona: {profile.structured_result.persona}</p>
                    <p className="text-white mt-4 font-bold">综合评级：低风险稳健用户</p>
                  </div>
                </div>
              </div>
            </div>
          );
        }

        function AppPanel({ profile }) {
          const metrics = profile.structured_result.metrics || {};
          const evidence = profile.structured_result.evidence || {};
          const apps = evidence.installed_apps || [];
          const tags = profile.structured_result.tags || [];
          const activeDays = metrics.active_days_30d || 0;
          const installedCount = metrics.installed_app_count || 0;
          const topCategory = evidence.top_category || 'unknown';
          const activityLevel = profile.structured_result.activity_level || 'unknown';
          const summary = profile.summary || '暂无 App 画像结果';
          const installScore = Math.min(installedCount * 20, 100);
          const activityScore = Math.min(activeDays * 3, 100);
          const retentionScore = installedCount > 0 ? Math.min(88, 48 + activeDays) : 42;
          const concentrationScore = apps.length > 0 ? Math.min(80, 40 + apps.length * 7) : 30;
          const mainPreferenceShare = apps.length > 0 ? Math.min(55, 28 + apps.length * 4) : 35;
          const appInsights = [
            { label: '核心分类稳定度', value: Math.max(18, concentrationScore), color: 'bg-blue-500', risk: '分类偏好清晰', riskLevel: 'low' },
            { label: '应用活跃覆盖', value: Math.max(12, activityScore), color: 'bg-cyan-500', risk: '近期活跃可见', riskLevel: 'safe' },
            { label: '安装留存表现', value: Math.max(20, retentionScore), color: 'bg-indigo-500', risk: '长期留存良好', riskLevel: 'low' },
            { label: '标签完整度', value: tags.length ? Math.min(90, tags.length * 18) : 24, color: 'bg-purple-500', risk: tags.length ? '标签提取正常' : '待补充数据', riskLevel: tags.length ? 'safe' : 'mid' }
          ];
          const timelineItems = [
            { time: '09:30', title: 'App Profile Started', sub: `Top Category: ${topCategory}`, icon: Smartphone, color: 'bg-blue-500' },
            { time: '09:36', title: 'Installed Apps Parsed', sub: apps.length ? `${apps.length} 个应用已识别` : '暂无安装应用数据', icon: Database, color: 'bg-cyan-500' },
            { time: '09:42', title: 'Activity Pattern Updated', sub: `活跃等级: ${activityLevel}`, icon: Search, color: 'bg-green-500' },
            { time: '09:50', title: 'App Summary Generated', sub: summary, icon: MousePointerClick, color: 'bg-slate-400', isLast: true }
          ];

          return (
            <div className="animate-in fade-in duration-500">
              <div className="flex items-center gap-3 mb-6 pb-4 border-b border-slate-100">
                <Smartphone className="w-8 h-8 text-blue-500" />
                <h2 className="text-2xl font-bold text-slate-800">Skill 1: App 画像 Agent</h2>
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
                        <p className="text-2xl font-bold text-slate-800">{installedCount} <span className="text-sm font-normal text-slate-500">apps</span></p>
                      </div>
                    </div>
                    <div className="bg-white p-5 rounded-2xl border border-slate-200 flex items-center gap-4 shadow-sm">
                      <div className="w-12 h-12 bg-cyan-100 rounded-full flex items-center justify-center text-cyan-600">
                        <Database className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-slate-500 font-medium mb-0.5">Top Category</p>
                        <p className="text-2xl font-bold text-slate-800">{topCategory}</p>
                      </div>
                    </div>
                    <div className="bg-white p-5 rounded-2xl border border-slate-200 flex items-center gap-4 shadow-sm">
                      <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center text-green-600">
                        <TrendingUp className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-slate-500 font-medium mb-0.5">Activity Level</p>
                        <p className="text-2xl font-bold text-slate-800">{activityLevel}</p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                    <h3 className="text-base font-bold text-slate-800 mb-6 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <PieChart className="w-5 h-5 text-slate-400" />
                        App 偏好分布与安装洞察
                      </div>
                      <span className="text-xs font-normal text-slate-500 bg-slate-100 px-2 py-1 rounded-md">应用画像模型</span>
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
                          <LegendDot color="bg-cyan-500" label={`Installed Apps (${Math.max(10, installScore)}%)`} />
                          <LegendDot color="bg-indigo-500" label={`Retention (${Math.max(10, Math.round(retentionScore / 2))}%)`} />
                          <LegendDot color="bg-purple-500" label={`Tags (${Math.max(10, tags.length ? tags.length * 10 : 12)}%)`} />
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
                              <div className={`${item.color} h-1.5 rounded-full transition-all duration-1000`} style={{ width: `${item.value}%` }} />
                              <span className="text-xs text-slate-400 ml-3">{item.value}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="col-span-1 md:col-span-4 space-y-6">
                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm h-auto relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-20 h-20 bg-blue-50 rounded-bl-full z-0"></div>
                    <div className="relative z-10">
                      <div className="flex justify-between items-center mb-6">
                        <h3 className="text-base font-bold text-slate-800">App 画像轨迹</h3>
                        <span className="text-xs font-medium bg-slate-100 text-slate-600 px-2 py-1 rounded">Today</span>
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

                    <h3 className="text-base font-bold text-white mb-5 relative z-10">Next App Predictions</h3>

                    <div className="flex items-center justify-between bg-slate-800/80 p-4 rounded-xl border border-slate-700/50 mb-3 relative z-10 backdrop-blur-sm gap-4">
                      <div>
                        <p className="text-xs text-slate-400 mb-1">Retention Confidence</p>
                        <p className="text-3xl font-bold text-cyan-400 flex items-center gap-1">
                          {Math.max(45, Math.min(95, Math.round((retentionScore + concentrationScore) / 2)))}%
                          <TrendingUp className="w-5 h-5 text-cyan-400" />
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-xs text-slate-400 mb-1">Predicted Focus</p>
                        <p className="text-lg font-bold text-white">{topCategory}</p>
                      </div>
                    </div>
                    <p className="text-xs text-slate-500 text-right relative z-10">{summary}</p>
                  </div>
                </div>
              </div>
            </div>
          );
        }

        function BehaviorPanel({ profile }) {
          const metrics = profile.structured_result.metrics || {};
          const evidence = profile.structured_result.evidence || {};
          const summary = profile.summary || '暂无行为画像结果';
          const avgSessionMinutes = metrics.avg_session_minutes || evidence.avg_session_minutes || 0;
          const loginDays30d = metrics.login_days_30d || evidence.login_days_30d || 0;
          const preference = evidence.purchase_preference || 'balanced';
          const engagementLevel = profile.structured_result.engagement_level || 'unknown';
          const ltvScore = Math.min(95, Math.max(45, loginDays30d * 3 + Math.min(avgSessionMinutes, 20)));
          const totalSpend = avgSessionMinutes > 0 ? avgSessionMinutes * 240 : 12500;
          const orderValue = avgSessionMinutes > 0 ? avgSessionMinutes * 8 + 34 : 450;
          const mainPreferenceShare = preference === 'premium_quality' ? 45 : preference === 'value_sensitive' ? 38 : 35;
          const behaviorInsights = [
            { label: '高频浏览设备评测', value: Math.min(92, loginDays30d * 3 + 12), color: 'bg-orange-500', risk: '冲动消费倾向', riskLevel: 'high' },
            { label: '比价与加入购物车', value: Math.min(88, avgSessionMinutes + 26), color: 'bg-blue-500', risk: '价格极度敏感', riskLevel: 'mid' },
            { label: '金融社区活跃度', value: Math.min(78, loginDays30d * 2 + 11), color: 'bg-green-500', risk: '多头借贷低风险', riskLevel: 'low' },
            { label: '夜间活跃频率', value: Math.min(65, Math.max(18, avgSessionMinutes / 2)), color: 'bg-purple-500', risk: '作息规律正常', riskLevel: 'safe' }
          ];
          const timelineItems = [
            { time: '10:02', title: 'App Launched', sub: `会话深度: ${engagementLevel}`, icon: Smartphone, color: 'bg-blue-500' },
            { time: '10:05', title: `Checked ${preference}`, sub: `近 30 天登录 ${loginDays30d} 天`, icon: Search, color: 'bg-green-500' },
            { time: '10:15', title: 'Behavior Snapshot Updated', sub: `平均会话 ${avgSessionMinutes} 分钟`, icon: ShoppingCart, color: 'bg-orange-500' },
            { time: '10:30', title: 'App Closed', sub: summary, icon: MousePointerClick, color: 'bg-slate-400', isLast: true }
          ];

          return (
            <div className="animate-in fade-in duration-500">
              <div className="flex items-center gap-3 mb-6 pb-4 border-b border-slate-100">
                <Activity className="w-8 h-8 text-orange-500" />
                <h2 className="text-2xl font-bold text-slate-800">Skill 2: 行为轨迹与价值预测 (Behavior & Value)</h2>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
                <div className="col-span-1 md:col-span-8 space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="bg-gradient-to-br from-amber-50 to-orange-50 p-5 rounded-2xl border border-orange-100 flex items-center gap-4">
                      <div className="w-12 h-12 bg-orange-500 rounded-full flex items-center justify-center text-white shadow-lg shadow-orange-500/30">
                        <Target className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-orange-600/80 font-medium mb-0.5">客户价值评分 (LTV)</p>
                        <p className="text-2xl font-bold text-slate-800">{ltvScore} <span className="text-sm font-normal text-slate-500">/100</span></p>
                      </div>
                    </div>
                    <div className="bg-white p-5 rounded-2xl border border-slate-200 flex items-center gap-4 shadow-sm">
                      <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center text-blue-600">
                        <CreditCard className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-slate-500 font-medium mb-0.5">总消费估值</p>
                        <p className="text-2xl font-bold text-slate-800">{formatCurrency(totalSpend)}</p>
                      </div>
                    </div>
                    <div className="bg-white p-5 rounded-2xl border border-slate-200 flex items-center gap-4 shadow-sm">
                      <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center text-green-600">
                        <TrendingUp className="w-6 h-6" />
                      </div>
                      <div>
                        <p className="text-sm text-slate-500 font-medium mb-0.5">客单价水平</p>
                        <p className="text-2xl font-bold text-slate-800">{formatCurrency(orderValue)}</p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                    <h3 className="text-base font-bold text-slate-800 mb-6 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <PieChart className="w-5 h-5 text-slate-400" />
                        偏好分布与行为风险洞察
                      </div>
                      <span className="text-xs font-normal text-slate-500 bg-slate-100 px-2 py-1 rounded-md">综合数据模型</span>
                    </h3>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                      <div className="flex flex-col items-center">
                        <div className="relative w-40 h-40 rounded-full flex items-center justify-center shadow-md mb-6" style={{ background: `conic-gradient(#f97316 0% ${mainPreferenceShare}%, #3b82f6 ${mainPreferenceShare}% ${mainPreferenceShare + 30}%, #22c55e ${mainPreferenceShare + 30}% ${mainPreferenceShare + 45}%, #8b5cf6 ${mainPreferenceShare + 45}% 100%)` }}>
                          <div className="absolute inset-0 m-5 bg-white rounded-full flex flex-col items-center justify-center shadow-inner">
                            <span className="text-2xl font-bold text-slate-800">{mainPreferenceShare}%</span>
                            <span className="text-xs text-slate-500">主偏好占比</span>
                          </div>
                        </div>
                        <div className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm w-full pl-2">
                          <LegendDot color="bg-orange-500" label={`${preference} (${mainPreferenceShare}%)`} />
                          <LegendDot color="bg-blue-500" label={`登录活跃 (${Math.max(10, 100 - mainPreferenceShare - 25)}%)`} />
                          <LegendDot color="bg-green-500" label={`会话深度 (${Math.max(10, Math.min(25, loginDays30d))}%)`} />
                          <LegendDot color="bg-purple-500" label={`价值信号 (${Math.max(10, Math.min(20, Math.round(avgSessionMinutes / 3 || 10)))}%)`} />
                        </div>
                      </div>

                      <div className="space-y-6 border-l border-slate-100 pl-6">
                        {behaviorInsights.map((item) => (
                          <div key={item.label}>
                            <div className="flex justify-between items-end mb-2 gap-4">
                              <span className="text-sm font-medium text-slate-700">{item.label}</span>
                              <span className={riskBadgeClass(item.riskLevel)}>{item.risk}</span>
                            </div>
                            <div className="w-full bg-slate-100 rounded-full h-1.5 flex items-center">
                              <div className={`${item.color} h-1.5 rounded-full transition-all duration-1000`} style={{ width: `${item.value}%` }} />
                              <span className="text-xs text-slate-400 ml-3">{item.value}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="col-span-1 md:col-span-4 space-y-6">
                  <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm h-auto relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-20 h-20 bg-blue-50 rounded-bl-full z-0"></div>
                    <div className="relative z-10">
                      <div className="flex justify-between items-center mb-6">
                        <h3 className="text-base font-bold text-slate-800">实时行为轨迹</h3>
                        <span className="text-xs font-medium bg-slate-100 text-slate-600 px-2 py-1 rounded">Today</span>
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

                    <h3 className="text-base font-bold text-white mb-5 relative z-10">Next Behavior Predictions</h3>

                    <div className="flex items-center justify-between bg-slate-800/80 p-4 rounded-xl border border-slate-700/50 mb-3 relative z-10 backdrop-blur-sm gap-4">
                      <div>
                        <p className="text-xs text-slate-400 mb-1">Purchase Probability</p>
                        <p className="text-3xl font-bold text-green-400 flex items-center gap-1">
                          {Math.min(95, Math.max(52, loginDays30d * 2 + Math.round(avgSessionMinutes / 2)))}%
                          <TrendingUp className="w-5 h-5 text-green-500" />
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-xs text-slate-400 mb-1">Predicted Category</p>
                        <p className="text-lg font-bold text-white">{preference}</p>
                      </div>
                    </div>
                    <p className="text-xs text-slate-500 text-right relative z-10">{summary}</p>
                  </div>
                </div>
              </div>
            </div>
          );
        }

        function CreditPanel({ profile }) {
          const metrics = profile.structured_result.metrics || {};
          const riskLevel = metrics.risk_level || '-';
          const riskPercentMap = { low: 35, medium: 62, high: 88 };
          const debtRatio = riskPercentMap[riskLevel] || 20;

          return (
            <div className="animate-in fade-in duration-500">
              <div className="flex items-center gap-3 mb-8 pb-4 border-b border-slate-100">
                <CreditCard className="w-8 h-8 text-slate-600" />
                <h2 className="text-2xl font-bold text-slate-800">Skill 3: 信用画像 Agent</h2>
              </div>
              <div className="grid grid-cols-1 xl:grid-cols-2 gap-8">
                <div className="border border-slate-200 rounded-xl p-6">
                  <h3 className="font-bold text-slate-700 mb-4 flex items-center gap-2">
                    <PieChart className="w-5 h-5" />
                    信用风险结构
                  </h3>
                  <div className="flex items-center justify-center py-6">
                    <div className="relative w-40 h-40 rounded-full border-8 border-slate-100 flex items-center justify-center">
                      <div className="absolute inset-0 rounded-full" style={{ background: `conic-gradient(#3b82f6 0 ${debtRatio}%, #cbd5e1 ${debtRatio}% 100%)` }} />
                      <div className="absolute inset-4 rounded-full bg-white" />
                      <div className="relative text-center">
                        <span className="block text-2xl font-bold text-slate-700">{debtRatio}%</span>
                        <span className="text-xs text-slate-500">风险映射值</span>
                      </div>
                    </div>
                  </div>
                  <div className="flex justify-center gap-4 text-sm mt-2">
                    <span className="flex items-center gap-1"><div className="w-3 h-3 bg-blue-500 rounded-full" /> 风险强度</span>
                    <span className="flex items-center gap-1"><div className="w-3 h-3 bg-slate-300 rounded-full" /> 稳定区间</span>
                  </div>
                </div>
                <div className="bg-slate-50 border border-slate-200 rounded-xl p-6">
                  <h3 className="font-bold text-slate-700 mb-4">信用历史指标</h3>
                  <div className="space-y-5">
                    <ProgressRow label="Credit Score Band" value={metrics.credit_score_band || '-'} widthClass="w-4/5" barClass="bg-blue-500" />
                    <ProgressRow label="Repayment Status" value={metrics.repayment_status || '-'} widthClass="w-full" barClass="bg-green-500" />
                    <ProgressRow label="Risk Level" value={riskLevel} widthClass={riskLevel === 'low' ? 'w-1/3' : riskLevel === 'medium' ? 'w-2/3' : 'w-full'} barClass="bg-slate-600" />
                  </div>
                </div>
              </div>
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

        function ProgressRow({ label, value, widthClass, barClass }) {
          return (
            <div>
              <div className="flex justify-between text-sm mb-1 text-slate-600">
                <span>{label}</span>
                <span className="text-slate-800 font-bold">{value}</span>
              </div>
              <div className="w-full bg-slate-200 rounded-full h-1.5">
                <div className={`${barClass} h-1.5 rounded-full ${widthClass}`} />
              </div>
            </div>
          );
        }

        function LegendDot({ color, label }) {
          return (
            <div className="flex items-center gap-2">
              <div className={`w-3 h-3 rounded-full ${color}`} />
              <span className="text-slate-600">{label}</span>
            </div>
          );
        }

        function TimelineItem({ time, title, sub, icon: Icon, color, isLast }) {
          return (
            <div className="relative pl-8 pb-8">
              {!isLast && <div className="absolute left-3.5 top-8 bottom-0 w-0.5 bg-slate-200" />}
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

        function formatCurrency(value) {
          return `¥${Number(value || 0).toLocaleString('en-US')}`;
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

        const root = createRoot(document.getElementById('root'));
        root.render(<App />);
    </script>
</body>
</html>
"""
