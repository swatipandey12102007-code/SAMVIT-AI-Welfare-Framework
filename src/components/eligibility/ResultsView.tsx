import React, { useState } from 'react';
import { ResultsViewProps, Scheme } from '../../types/eligibility';

export const ResultsView: React.FC<ResultsViewProps> = ({
  data,
  onEdit,
  onClear,
}) => {
  const [isSummaryExpanded, setIsSummaryExpanded] = useState<boolean>(false);
  const [selectedModalScheme, setSelectedModalScheme] = useState<Scheme | null>(null);
  const [activeTab, setActiveTab] = useState<'benefits' | 'eligibility' | 'process' | 'documents'>('benefits');

  const { userAnswers, matchedSchemes, lastUpdated } = data;

  const formattedDate = lastUpdated
    ? new Date(lastUpdated).toLocaleDateString(undefined, {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      })
    : 'Recently';

  const getBadgeStyle = (financialType?: string) => {
    switch (financialType) {
      case 'Loan':
        return 'bg-blue-50 text-blue-700 border-blue-200';
      case 'Subsidy':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'Credit Guarantee':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      default:
        return 'bg-indigo-50 text-indigo-700 border-indigo-200';
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto my-4 px-4">
      {/* Top Banner & Control Bar */}
      <div className="card border-0 shadow-lg rounded-4 overflow-hidden bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white p-6 md:p-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 bg-emerald-500/20 text-emerald-400 text-xs font-bold px-3 py-1 rounded-full border border-emerald-500/30 mb-2">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              Assessment Completed ({formattedDate})
            </span>
            <h1 className="text-2xl md:text-3xl font-extrabold font-outfit text-white">
              Your Matched Government Schemes ({matchedSchemes.length})
            </h1>
            <p className="text-slate-300 text-sm mt-1 max-w-xl">
              Based on your profile, we calculated direct match scores against government micro-credit & loan schemes.
            </p>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            <button
              type="button"
              onClick={onEdit}
              className="px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-900 font-bold rounded-xl text-sm shadow-md transition-all flex items-center gap-1.5"
            >
              <span>✏️</span> Edit / Retake Assessment
            </button>
            <button
              type="button"
              onClick={onClear}
              className="px-4 py-2.5 bg-rose-600/20 hover:bg-rose-600 text-rose-200 hover:text-white font-bold rounded-xl text-sm border border-rose-500/30 transition-all flex items-center gap-1.5"
            >
              <span>🗑️</span> Clear My Data
            </button>
          </div>
        </div>
      </div>

      {/* TOP SECTION: Compact Collapsible Summary Card */}
      <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden transition-all">
        <button
          type="button"
          onClick={() => setIsSummaryExpanded((prev) => !prev)}
          className="w-full px-6 py-4 flex items-center justify-between bg-slate-50 hover:bg-slate-100/80 transition-colors text-left"
        >
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-indigo-100 text-indigo-700 flex items-center justify-center font-bold text-base">
              📋
            </div>
            <div>
              <h3 className="font-bold text-slate-800 text-sm md:text-base">
                Filled Profile Criteria Summary
              </h3>
              <p className="text-xs text-slate-500">
                {userAnswers.gender}, {userAnswers.age} yrs • Category: {userAnswers.category} • Income: ₹{Number(userAnswers.annualIncome).toLocaleString()} p.a.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 text-indigo-600 text-xs font-bold">
            <span>{isSummaryExpanded ? 'Hide Details' : 'Expand Details'}</span>
            <span className={`transform transition-transform ${isSummaryExpanded ? 'rotate-180' : ''}`}>
              ▼
            </span>
          </div>
        </button>

        {/* Collapsible Content Body */}
        {isSummaryExpanded && (
          <div className="p-6 border-t border-slate-200 bg-white grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
            <div className="p-3 bg-slate-50 rounded-xl">
              <span className="text-slate-400 font-medium block">Age & Gender</span>
              <span className="text-slate-800 font-bold">{userAnswers.age} Yrs, {userAnswers.gender}</span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl">
              <span className="text-slate-400 font-medium block">Social Category</span>
              <span className="text-slate-800 font-bold">{userAnswers.category}</span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl">
              <span className="text-slate-400 font-medium block">State & Location</span>
              <span className="text-slate-800 font-bold">{userAnswers.state} {userAnswers.district ? `(${userAnswers.district})` : ''}</span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl">
              <span className="text-slate-400 font-medium block">Annual Income</span>
              <span className="text-slate-800 font-bold">₹{Number(userAnswers.annualIncome).toLocaleString()}</span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl">
              <span className="text-slate-400 font-medium block">Primary Occupation</span>
              <span className="text-slate-800 font-bold">{userAnswers.occupation}</span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl">
              <span className="text-slate-400 font-medium block">Required Loan Amount</span>
              <span className="text-slate-800 font-bold">₹{Number(userAnswers.loanAmount).toLocaleString()}</span>
            </div>
            <div className="p-3 bg-slate-50 rounded-xl col-span-2">
              <span className="text-slate-400 font-medium block">Loan Purpose</span>
              <span className="text-slate-800 font-bold">{userAnswers.loanPurpose}</span>
            </div>
          </div>
        )}
      </div>

      {/* MIDDLE SECTION: Grid / List of Matched Schemes */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-extrabold text-slate-800 font-outfit">
            Recommended Government Financial Schemes
          </h2>
          <span className="text-xs text-slate-500 font-semibold">
            Sorted by Match Percentage
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {matchedSchemes.map((scheme) => {
            return (
              <div
                key={scheme.id}
                className="bg-white rounded-2xl shadow-sm hover:shadow-md border border-slate-200 overflow-hidden flex flex-col justify-between transition-all"
              >
                <div className="p-6 space-y-4">
                  {/* Top Category Badge & Financial Badge & Match Percentage */}
                  <div className="flex items-start justify-between gap-2 flex-wrap">
                    <div className="flex items-center gap-2">
                      <span className={`px-2.5 py-1 text-xs font-bold rounded-full border ${getBadgeStyle(scheme.financial_type)}`}>
                        💳 {scheme.financial_type || 'Financial'}
                      </span>
                      <span className="px-2.5 py-1 bg-slate-100 text-slate-700 font-semibold rounded-full text-xs">
                        {scheme.benefit_type || scheme.category}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5 bg-emerald-50 text-emerald-700 font-extrabold text-sm px-3 py-1 rounded-full border border-emerald-200">
                      <span>⚡</span>
                      <span>{scheme.matchScore}% Match</span>
                    </div>
                  </div>

                  {/* Title */}
                  <div>
                    <h3 className="text-lg font-bold text-slate-900 leading-snug">
                      {scheme.title || scheme.scheme_name}
                    </h3>
                  </div>

                  {/* Target Beneficiaries & Financial Type Summary */}
                  <div className="grid grid-cols-2 gap-3 text-xs p-3 bg-slate-50 rounded-xl">
                    <div>
                      <span className="text-slate-400 block font-medium">Target Beneficiaries</span>
                      <strong className="text-slate-800 text-xs font-bold truncate block">
                        {scheme.target_beneficiaries || 'Individual Entrepreneurs'}
                      </strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block font-medium">Application Mode</span>
                      <strong className="text-indigo-700 font-bold">
                        {scheme.application_mode || 'Online / Bank'}
                      </strong>
                    </div>
                  </div>

                  {/* Eligibility Rationale */}
                  <div className="space-y-1.5">
                    <span className="text-xs font-bold text-slate-700 block">
                      Why you match this scheme:
                    </span>
                    <ul className="space-y-1 text-xs text-slate-600">
                      {scheme.eligibilityRationale.map((reason, idx) => (
                        <li key={idx} className="flex items-start gap-1.5">
                          <span className="text-emerald-500 font-bold">✓</span>
                          <span>{reason}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Card Action Footer */}
                <div className="p-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between gap-3">
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedModalScheme(scheme);
                      setActiveTab('benefits');
                    }}
                    className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs rounded-xl shadow-sm transition-all flex items-center gap-1.5"
                  >
                    <span>🔍</span> View Complete Details & Process
                  </button>

                  {(scheme.officialSourceUrl || scheme.source_url) && (
                    <a
                      href={scheme.officialSourceUrl || scheme.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="px-3 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold text-xs rounded-xl transition-all"
                    >
                      Portal ↗
                    </a>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* 4-TAB SCHEME DETAILS MODAL */}
      {selectedModalScheme && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto animate-fade-in">
          <div className="bg-white rounded-3xl shadow-2xl max-w-3xl w-full max-h-[90vh] flex flex-col overflow-hidden border border-slate-100">
            {/* Modal Header */}
            <div className="p-6 bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white flex items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 mb-2">
                  <span className={`px-2.5 py-0.5 text-xs font-bold rounded-full ${getBadgeStyle(selectedModalScheme.financial_type)}`}>
                    💳 {selectedModalScheme.financial_type || 'Financial Scheme'}
                  </span>
                  <span className="text-xs bg-emerald-500/20 text-emerald-400 font-bold px-2.5 py-0.5 rounded-full border border-emerald-500/30">
                    ⚡ {selectedModalScheme.matchScore}% Match
                  </span>
                </div>
                <h3 className="text-xl font-bold font-outfit text-white">
                  {selectedModalScheme.scheme_name || selectedModalScheme.title}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedModalScheme(null)}
                className="text-slate-400 hover:text-white font-bold text-xl p-2 rounded-full hover:bg-white/10 transition-colors"
              >
                ✕
              </button>
            </div>

            {/* Modal Navigation Tabs */}
            <div className="flex border-b border-slate-200 bg-slate-50 text-xs md:text-sm font-bold text-slate-600">
              <button
                type="button"
                onClick={() => setActiveTab('benefits')}
                className={`flex-1 py-3 px-4 text-center border-b-2 transition-all ${
                  activeTab === 'benefits'
                    ? 'border-indigo-600 text-indigo-600 bg-white font-extrabold'
                    : 'border-transparent hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                💰 Benefits & Terms
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('eligibility')}
                className={`flex-1 py-3 px-4 text-center border-b-2 transition-all ${
                  activeTab === 'eligibility'
                    ? 'border-indigo-600 text-indigo-600 bg-white font-extrabold'
                    : 'border-transparent hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                🎯 Eligibility Rules
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('process')}
                className={`flex-1 py-3 px-4 text-center border-b-2 transition-all ${
                  activeTab === 'process'
                    ? 'border-indigo-600 text-indigo-600 bg-white font-extrabold'
                    : 'border-transparent hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                📝 Application Process
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('documents')}
                className={`flex-1 py-3 px-4 text-center border-b-2 transition-all ${
                  activeTab === 'documents'
                    ? 'border-indigo-600 text-indigo-600 bg-white font-extrabold'
                    : 'border-transparent hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                📄 Documents & Portal
              </button>
            </div>

            {/* Modal Body Content */}
            <div className="p-6 overflow-y-auto space-y-4 text-slate-700 text-sm flex-1">
              {/* TAB 1: Financial Benefits & Terms */}
              {activeTab === 'benefits' && (
                <div className="space-y-4">
                  <div className="p-4 bg-indigo-50/50 rounded-2xl border border-indigo-100">
                    <span className="text-xs font-bold text-indigo-600 block uppercase mb-1">
                      Financial Type & Benefit Mode
                    </span>
                    <p className="font-extrabold text-slate-900">
                      {selectedModalScheme.financial_type} ({selectedModalScheme.benefit_type || 'Cash / In-Kind Assistance'})
                    </p>
                  </div>

                  <div>
                    <h4 className="font-bold text-slate-900 mb-2 text-base">Key Benefits Details:</h4>
                    {selectedModalScheme.benefits ? (
                      <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 whitespace-pre-line leading-relaxed text-slate-700">
                        {selectedModalScheme.benefits.replace(/&amp;/g, '&')}
                      </div>
                    ) : (
                      <p className="text-slate-500 italic">No specific text benefits listed. Refer to official guidelines.</p>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 2: Eligibility Rules */}
              {activeTab === 'eligibility' && (
                <div className="space-y-4">
                  <div className="p-4 bg-slate-50 rounded-2xl border border-slate-200">
                    <span className="text-xs font-bold text-slate-500 block uppercase mb-1">
                      Target Beneficiaries
                    </span>
                    <p className="font-bold text-slate-800">
                      {selectedModalScheme.target_beneficiaries || 'Individuals, Micro-Enterprises, Artisans, and Students.'}
                    </p>
                  </div>

                  <div>
                    <h4 className="font-bold text-slate-900 mb-2 text-base">Eligibility Criteria:</h4>
                    {selectedModalScheme.eligibility ? (
                      <ul className="space-y-2">
                        {selectedModalScheme.eligibility
                          .replace(/&amp;/g, '&')
                          .split(';')
                          .map((rule, idx) => (
                            <li key={idx} className="flex items-start gap-2 bg-slate-50 p-3 rounded-xl border border-slate-100">
                              <span className="text-indigo-600 font-bold">•</span>
                              <span className="text-slate-800 leading-snug">{rule.trim()}</span>
                            </li>
                          ))}
                      </ul>
                    ) : (
                      <p className="text-slate-500 italic">Refer to scheme authority guidelines for detailed terms.</p>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 3: Application Process */}
              {activeTab === 'process' && (
                <div className="space-y-4">
                  <div className="flex items-center gap-3 p-3 bg-amber-50 rounded-xl border border-amber-200 text-amber-800 font-bold text-xs">
                    <span>💡 Application Mode:</span>
                    <span className="uppercase bg-amber-200/60 px-2 py-0.5 rounded-md">
                      {selectedModalScheme.application_mode || 'Offline / Online'}
                    </span>
                  </div>

                  <div>
                    <h4 className="font-bold text-slate-900 mb-2 text-base">Step-by-Step Application Steps:</h4>
                    {selectedModalScheme.application_process ? (
                      <div className="space-y-3">
                        {selectedModalScheme.application_process
                          .replace(/&amp;/g, '&')
                          .split(/\||\n/)
                          .map((step, idx) => (
                            <div key={idx} className="p-3.5 bg-slate-50 rounded-xl border border-slate-200 text-slate-800 leading-relaxed text-xs md:text-sm">
                              {step.trim()}
                            </div>
                          ))}
                      </div>
                    ) : (
                      <p className="text-slate-500 italic">Instructions available at local implementing bank or department office.</p>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 4: Documents Required & Official Portal Link */}
              {activeTab === 'documents' && (
                <div className="space-y-4">
                  <div>
                    <h4 className="font-bold text-slate-900 mb-2 text-base">Mandatory Documents Checklist:</h4>
                    {selectedModalScheme.requiredDocuments && selectedModalScheme.requiredDocuments.length > 0 ? (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                        {selectedModalScheme.requiredDocuments.map((doc, idx) => (
                          <div key={idx} className="flex items-center gap-2.5 p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs font-bold text-slate-800">
                            <span className="text-emerald-500 text-sm">📄</span>
                            <span>{doc.replace(/&amp;/g, '&')}</span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-slate-500 italic">Standard identity (Aadhaar/PAN) and bank details required.</p>
                    )}
                  </div>

                  {(selectedModalScheme.officialSourceUrl || selectedModalScheme.source_url) && (
                    <div className="pt-4 border-t border-slate-200 text-center">
                      <a
                        href={selectedModalScheme.officialSourceUrl || selectedModalScheme.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center justify-center gap-2 px-6 py-3 bg-gradient-to-r from-indigo-600 to-indigo-700 hover:from-indigo-700 hover:to-indigo-800 text-white font-extrabold rounded-2xl shadow-md transition-all text-sm"
                      >
                        <span>Visit Official Portal Application Page</span>
                        <span>↗</span>
                      </a>
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="p-4 bg-slate-50 border-t border-slate-200 flex justify-end">
              <button
                type="button"
                onClick={() => setSelectedModalScheme(null)}
                className="px-5 py-2.5 bg-slate-800 hover:bg-slate-900 text-white font-bold text-xs rounded-xl shadow transition-all"
              >
                Close Window
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
