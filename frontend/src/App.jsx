import React, { useState, useEffect, useRef } from 'react';
import { Play, Loader2, CheckCircle, Package, User, ChevronDown, ChevronRight, Search } from 'lucide-react';
import ReactMarkdown from 'react-markdown';

export default function App() {
  const [productName, setProductName] = useState('GlowStep: Smart Stair Safety Lights');
  const [brandGuidelines, setBrandGuidelines] = useState('Modern, innovative, and approachable. Colors: deep blue and white. Target: tech-savvy professionals aged 25-45.');

  const [isCampaignRunning, setIsCampaignRunning] = useState(false);
  const [logs, setLogs] = useState([]);
  const [agentOutputs, setAgentOutputs] = useState([]);
  const [currentAgent, setCurrentAgent] = useState(null);
  const [finalResult, setFinalResult] = useState(null);
  const [error, setError] = useState(null);
  const [generatedImages, setGeneratedImages] = useState({});

  // Track expanded state for accordions
  const [expandedSections, setExpandedSections] = useState({});

  const toggleSection = (agentName) => {
    setExpandedSections(prev => ({ ...prev, [agentName]: !prev[agentName] }));
  };

  const startCampaign = async (e) => {
    e.preventDefault();
    setIsCampaignRunning(true);
    setLogs([]);
    setAgentOutputs([]);
    setCurrentAgent(null);
    setFinalResult(null);
    setError(null);
    setExpandedSections({});
    setGeneratedImages({});

    try {
      const response = await fetch('http://localhost:8001/api/run-campaign', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ product_name: productName, brand_guidelines: brandGuidelines })
      });

      if (!response.ok) throw new Error('Failed to start campaign');

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        const events = buffer.split('\r\n\r\n');
        buffer = events.pop();

        for (const eventStr of events) {
          if (!eventStr.startsWith('event:')) continue;

          const lines = eventStr.split('\r\n');
          let eventDataStr = null;

          lines.forEach(line => {
            if (line.startsWith('data: ')) eventDataStr = line.substring(6);
          });

          if (eventDataStr) {
            try {
              const data = JSON.parse(eventDataStr);

              // --- Handle General Status & Updates ---
              if (data.type === 'status' || data.type === 'update') {
                setLogs(prev => [...prev, data.message]);
                if (data.agent) setCurrentAgent(data.agent);
              }

              // --- Handle Tool Calls ---
              if (data.type === 'tool_call') {
                setLogs(prev => [...prev, `🔎 ${data.agent_name} is using ${data.tool_name}... (Query: ${data.query})`]);
                setCurrentAgent(data.agent_name);
              }

              // --- Handle Structured Agent Results ---
              if (data.type === 'task_result') {
                setAgentOutputs(prev => [...prev, {
                  agent: data.agent_name,
                  outputType: data.output_type,
                  content: data.content
                }]);
                setLogs(prev => [...prev, `✅ ${data.agent_name} completed task.`]);
                // Auto-expand this section when it completes
                setExpandedSections(prev => ({ ...prev, [data.agent_name]: true }));
              }

              // --- Handle Generated Images ---
              if (data.type === 'image_generated') {
                setGeneratedImages(prev => ({ ...prev, [data.creative_index]: `http://localhost:8001${data.image_url}` }));
                setLogs(prev => [...prev, `🖼️ Image ${data.creative_index + 1} generated successfully.`]);
              }

              // --- Handle Campaign Completion ---
              if (data.type === 'complete') {
                setFinalResult(data.result);
                setIsCampaignRunning(false);
                setCurrentAgent(null);
                setLogs(prev => [...prev, "🚀 Campaign completed successfully."]);
              }

              // --- Handle Errors ---
              if (data.type === 'error') {
                setError(data.message);
                setIsCampaignRunning(false);
                setCurrentAgent(null);
              }
            } catch (e) {
              console.log("Failed to parse event:", eventDataStr);
            }
          }
        }
      }
    } catch (err) {
      setError(err.message);
      setIsCampaignRunning(false);
      setCurrentAgent(null);
    }
  };


  // Helper to render specific structured content based on agent type
  const renderAgentContent = (output) => {
    const { outputType, content } = output;

    // Defensive helper to safely render anything that might unexpectedly be an object
    const safeString = (val) => {
      if (typeof val === 'string' || typeof val === 'number') return val;
      return JSON.stringify(val);
    };

    if (outputType === 'strategic_brief') {
      return (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
          {content.market_trends && (
            <div className="bg-gray-50 border border-gray-200 rounded-xl p-4">
              <h4 className="font-bold text-gray-800 mb-2">📈 Market Trends</h4>
              <ul className="list-disc pl-5 text-sm space-y-1 text-gray-600">
                {Array.isArray(content.market_trends) ? content.market_trends.map((t, i) => <li key={i}>{safeString(t)}</li>) : <li>{safeString(content.market_trends)}</li>}
              </ul>
            </div>
          )}
          {content.competitors && (
            <div className="bg-gray-50 border border-gray-200 rounded-xl p-4">
              <h4 className="font-bold text-gray-800 mb-2">⚔️ Competitors</h4>
              <ul className="list-disc pl-5 text-sm space-y-1 text-gray-600">
                {Array.isArray(content.competitors) ? content.competitors.map((c, i) => <li key={i}>{safeString(c)}</li>) : <li>{safeString(content.competitors)}</li>}
              </ul>
            </div>
          )}
          {content.target_audience && (
            <div className="bg-gray-50 border border-gray-200 rounded-xl p-4 md:col-span-2">
              <h4 className="font-bold text-gray-800 mb-2">🎯 Target Audience</h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Object.entries(content.target_audience).map(([key, value], i) => (
                  <div key={i} className="bg-white p-3 rounded-lg border border-gray-100 shadow-sm">
                    <span className="font-bold text-sm capitalize text-blue-700 border-b border-blue-100 pb-1 mb-2 block">{key.replace(/_/g, ' ')}</span>
                    {typeof value === 'object' && value !== null ? (
                      <div className="text-sm text-gray-600 space-y-2 mt-2">
                        {Object.entries(value).map(([subKey, subValue], j) => (
                          <div key={j}>
                            <strong className="capitalize text-gray-700">{subKey.replace(/_/g, ' ')}:</strong>
                            {Array.isArray(subValue) ? (
                              <ul className="list-disc pl-5 mt-1 text-gray-600 space-y-1">
                                {subValue.map((item, k) => <li key={k}>{safeString(item)}</li>)}
                              </ul>
                            ) : typeof subValue === 'object' && subValue !== null ? (
                              <div className="pl-3 border-l-2 border-blue-200 ml-1 mt-1 space-y-1">
                                {Object.entries(subValue).map(([deepKey, deepVal], k) => (
                                  <div key={k}>
                                    <strong className="capitalize text-xs text-gray-500">{deepKey.replace(/_/g, ' ')}:</strong> <span className="text-gray-600">{safeString(deepVal)}</span>
                                  </div>
                                ))}
                              </div>
                            ) : (
                              <span className="ml-1">{safeString(subValue)}</span>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-600 mt-1">{safeString(value)}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      );
    }

    if (outputType === 'copy_and_outline') {
      return (
        <div className="mt-4 flex flex-col gap-6">
          <div>
            <h4 className="font-bold text-gray-800 mb-3">📱 Social Media Posts</h4>
            <div className="grid grid-cols-1 gap-4">
              {content.social_posts && Object.entries(content.social_posts).map(([platform, post], i) => (
                <div key={i} className="bg-gray-50 border border-gray-200 rounded-xl p-4 border-l-4 border-l-blue-500">
                  <h5 className="font-bold text-blue-800 mb-2 capitalize flex items-center gap-2">
                    {platform === 'twitter' ? '🐦 Twitter/X' : platform === 'linkedin' ? '💼 LinkedIn' : '📸 Instagram'}
                  </h5>
                  <p className="text-sm text-gray-700 whitespace-pre-wrap">{post ? safeString(post.content || post) : ''}</p>
                  {post && post.hashtags && Array.isArray(post.hashtags) && post.hashtags.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {post.hashtags.map((tag, j) => (
                        <span key={j} className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-md">{safeString(tag)}</span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
          {content.blog_outline && (
            <div>
              <h4 className="font-bold text-gray-800 mb-3">📝 Blog Outline: {safeString(content.blog_outline.title)}</h4>
              <div className="bg-orange-50 border border-orange-100 rounded-xl p-4">
                <ul className="list-disc pl-5 text-sm space-y-3 text-gray-700">
                  {content.blog_outline.sections && Array.isArray(content.blog_outline.sections) &&
                    content.blog_outline.sections.map((sec, i) => (
                      <li key={i}>
                        {typeof sec === 'object' && sec !== null ? (
                          <div>
                            <strong>{sec.heading ? safeString(sec.heading) : 'Section'}</strong>
                            {sec.subpoints && Array.isArray(sec.subpoints) && (
                              <ul className="list-circle pl-5 mt-1 text-gray-600 space-y-1">
                                {sec.subpoints.map((sub, j) => <li key={j}>{safeString(sub)}</li>)}
                              </ul>
                            )}
                            {!sec.heading && !sec.subpoints && <span>{JSON.stringify(sec)}</span>}
                          </div>
                        ) : safeString(sec)}
                      </li>
                    ))
                  }
                  <li className="font-semibold text-orange-800 mt-3 pt-2 border-t border-orange-200">
                    CTA: {safeString(content.blog_outline.cta)}
                  </li>
                </ul>
              </div>
            </div>
          )}
        </div>
      );
    }

    if (outputType === 'ad_creatives') {
      return (
        <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4">
          {content.ad_creatives && Array.isArray(content.ad_creatives) && content.ad_creatives.map((ad, i) => (
            <div key={i} className="bg-purple-50 border border-purple-100 rounded-xl overflow-hidden flex flex-col">
              {/* Generated Image */}
              <div className="relative w-full aspect-square bg-purple-100">
                {generatedImages[i] ? (
                  <img
                    src={generatedImages[i]}
                    alt={`Ad Creative ${i + 1}`}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-full flex flex-col items-center justify-center gap-3">
                    <Loader2 className="w-8 h-8 text-purple-400 animate-spin" />
                    <span className="text-xs text-purple-500 font-medium">Generating image...</span>
                  </div>
                )}
              </div>
              <div className="p-4 flex flex-col flex-1">
                <h4 className="font-bold text-purple-900 mb-2 border-b border-purple-200 pb-2 flex items-center gap-2">
                  ✨ Creative {i + 1}
                </h4>
                <div className="space-y-2 text-sm text-gray-700 flex-1">
                  <p><span className="font-semibold text-purple-700">Platform:</span> {safeString(ad.platform)}</p>
                  <p><span className="font-semibold text-purple-700">Mood:</span> {safeString(ad.mood)}</p>
                  <p><span className="font-semibold text-purple-700">Style:</span> {safeString(ad.style)}</p>
                  <p><span className="font-semibold text-purple-700">Colors:</span> {safeString(ad.color_palette)}</p>
                </div>
                <div className="mt-4 bg-white p-3 rounded border border-purple-100 text-xs italic text-gray-600">
                  "{safeString(ad.prompt)}"
                </div>
              </div>
            </div>
          ))}
        </div>
      );
    }

    if (outputType === 'manager_review') {
      return (
        <div className="mt-4">
          <div className="flex items-center gap-3 mb-4">
            <div className={`px-4 py-2 rounded-full font-bold text-sm ${content.verdict === 'PASS' ? 'bg-green-100 text-green-700 border border-green-200' : 'bg-red-100 text-red-700 border border-red-200'}`}>
              {content.verdict === 'PASS' ? '🟢 APPROVED FOR LAUNCH' : '🔴 REVISION NEEDED'}
            </div>
          </div>

          <div className="bg-gray-50 border border-gray-200 rounded-xl p-4 mb-4">
            <h4 className="font-bold text-gray-800 mb-2">📋 Agent Feedback</h4>
            <ul className="list-disc pl-5 text-sm space-y-1 text-gray-700">
              {content.feedback && Array.isArray(content.feedback) && content.feedback.map((f, i) => <li key={i}>{safeString(f)}</li>)}
            </ul>
          </div>

          <div className="bg-blue-50 border border-blue-100 rounded-xl p-4">
            <h4 className="font-bold text-blue-900 mb-2">🏁 Campaign Summary</h4>
            <p className="text-sm text-blue-800">{safeString(content.final_summary)}</p>
          </div>
        </div>
      );
    }

    // Fallback for unexpected structured json or raw text 
    if (content && content.raw_text) {
      return (
        <div className="p-4 bg-gray-50 border border-gray-200 rounded-xl mt-4">
          <ReactMarkdown className="text-sm text-gray-700 prose prose-sm max-w-none">{content.raw_text}</ReactMarkdown>
        </div>
      );
    }
    return (
      <div className="p-4 bg-gray-50 border border-gray-200 rounded-xl mt-4 text-sm text-gray-700">
        {typeof content === 'object' ? (
          <div className="space-y-2">
            {Object.entries(content).map(([key, value], i) => (
              <div key={i}>
                <strong className="capitalize text-gray-800">{key.replace(/_/g, ' ')}:</strong>
                <span className="ml-2">{typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value)}</span>
              </div>
            ))}
          </div>
        ) : (
          <pre className="whitespace-pre-wrap">{String(content)}</pre>
        )}
      </div>
    );
  };


  return (
    <div className="min-h-screen bg-gray-50 flex py-10 px-4 md:px-10 gap-8">

      {/* Sidebar: Inputs */}
      <div className="w-1/3 bg-white p-6 rounded-2xl shadow-sm border border-gray-100 h-fit sticky top-10 flex flex-col gap-6">
        <div>
          <h1 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-600 to-teal-400 flex items-center gap-2 mb-2">
            <Package className="text-blue-600" /> Agency AI
          </h1>
          <p className="text-sm text-gray-500">Autonomous Marketing Crew</p>
        </div>

        <form onSubmit={startCampaign} className="space-y-4">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Product Name</label>
            <input
              type="text"
              value={productName}
              onChange={e => setProductName(e.target.value)}
              className="w-full xl p-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none"
              disabled={isCampaignRunning}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-1">Brand Guidelines</label>
            <textarea
              value={brandGuidelines}
              onChange={e => setBrandGuidelines(e.target.value)}
              className="w-full p-2.5 border border-gray-300 rounded-lg h-32 text-sm focus:ring-2 focus:ring-blue-500 focus:outline-none"
              disabled={isCampaignRunning}
              required
            />
          </div>
          <button
            type="submit"
            disabled={isCampaignRunning}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-medium p-3 rounded-xl flex items-center justify-center gap-2 disabled:opacity-50 transition-colors shadow-sm"
          >
            {isCampaignRunning ? <Loader2 className="animate-spin" /> : <Play size={20} />}
            {isCampaignRunning ? 'Campaign in Progress...' : 'Launch Campaign'}
          </button>
        </form>

        {/* Live Logs Terminal */}
        <div className="bg-slate-900 rounded-xl p-4 font-mono text-xs text-green-400 h-64 overflow-y-auto shadow-inner flex flex-col">
          <div className="font-bold text-gray-400 mb-2 border-b border-gray-700 pb-2">ACTIVITY LOG</div>
          {logs.length === 0 && <span className="text-slate-500">Ready to initiate launch sequence...</span>}
          {logs.map((log, index) => (
            <div key={index} className="mb-1.5 flex items-start gap-2">
              <span className="text-blue-400 mt-0.5 shrink-0">›</span>
              <span className="leading-tight break-words">{log}</span>
            </div>
          ))}
          {isCampaignRunning && (
            <div className="mt-4 flex items-center gap-2 text-yellow-400 animate-pulse border-t border-slate-700 pt-2 shrink-0">
              <Loader2 size={12} className="animate-spin" />
              Active: {currentAgent || "System Initialization"}...
            </div>
          )}
          {error && <div className="text-red-400 mt-4">❌ Error: {error}</div>}
        </div>
      </div>

      {/* Main Content: Document Feed */}
      <div className="w-2/3 flex flex-col gap-6 pb-20">

        {agentOutputs.length === 0 && !isCampaignRunning && (
          <div className="flex-1 flex flex-col items-center justify-center text-gray-400 border-2 border-dashed border-gray-200 rounded-3xl p-10">
            <Package size={64} className="mb-4 text-gray-300" />
            <h3 className="text-xl font-medium text-gray-500">No Campaign Running</h3>
            <p className="text-center mt-2 max-w-sm">Enter your product details and launch the campaign. Agent outputs will securely appear here.</p>
          </div>
        )}

        {/* Render each Agent's output as an Accordion */}
        {agentOutputs.map((output, idx) => {
          const isExpanded = expandedSections[output.agent];

          return (
            <div key={idx} className="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden animate-in fade-in slide-in-from-bottom-4 duration-500 transition-all">

              {/* Accordion Header */}
              <div
                onClick={() => toggleSection(output.agent)}
                className="bg-gray-50/50 hover:bg-gray-50 cursor-pointer px-6 py-4 flex items-center gap-3 transition-colors"
              >
                <div className="bg-blue-100 p-2 rounded-lg">
                  <User size={20} className="text-blue-600" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-gray-900">{output.agent}</h2>
                </div>
                <div className="ml-auto flex items-center gap-3">
                  <CheckCircle size={20} className="text-green-500" />
                  {isExpanded ? <ChevronDown size={20} className="text-gray-400" /> : <ChevronRight size={20} className="text-gray-400" />}
                </div>
              </div>

              {/* Accordion Body */}
              {isExpanded && (
                <div className="px-6 pb-6 border-t border-gray-100">
                  {renderAgentContent(output)}
                </div>
              )}
            </div>
          )
        })}

        {isCampaignRunning && (
          <div className="bg-white rounded-2xl shadow-sm border border-blue-100 p-10 flex flex-col items-center justify-center animate-pulse gap-5 text-blue-600">
            <div className="relative">
              <Loader2 size={48} className="animate-spin text-blue-400" />
              <div className="absolute inset-0 flex items-center justify-center">
                <User size={20} className="text-blue-600" />
              </div>
            </div>
            <div className="text-center">
              <p className="font-bold text-lg text-gray-900">{currentAgent || "System"}</p>
              <p className="text-sm font-medium text-blue-600 mt-1">is actively analyzing and drafting...</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
