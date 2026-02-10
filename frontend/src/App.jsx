import { useState, useEffect } from 'react';
import { Search, SlidersHorizontal, Settings, BookOpen, Layers, ArrowLeft, ExternalLink } from 'lucide-react';
import './index.css';

// Mock Data for Visualization
const MOCK_RESULTS = [
    {
        id: 'scholar_1',
        title: 'Quantum Computing Applications in Drug Discovery',
        authors: 'Martinez, Elena, Thompson, David',
        journal: 'Science Advances',
        year: 2024,
        citations: 128,
        status: 'Published',
        if: 14.2,
        abstract: 'An in-depth look at how quantum algorithms are revolutionizing the pharmaceutical industry.'
    },
    {
        id: 'scholar_2',
        title: 'Topological Materials for Quantum Information Processing',
        authors: 'Ivanov, Dmitri, Zhao, Mei-Ling',
        journal: 'Physical Review X',
        year: 2024,
        citations: 156,
        status: 'Preprint',
        if: 12.7,
        abstract: 'Exploration of topological phases of matter for stable quantum bits.'
    },
    {
        id: 'scholar_3',
        title: 'Sustainable Energy Storage: Advances in Solid-State Batteries',
        authors: 'Nakamura, Kenji, Singh, Priya',
        journal: 'Energy & Environmental Science',
        year: 2024,
        citations: 234,
        status: 'Published',
        if: 11.3,
        abstract: 'Solid-state batteries represent a promising next-generation energy storage technology. This paper reviews recent advances in solid electrolyte materials and interface engineering.'
    }
];

function App() {
    const [selectedPaper, setSelectedPaper] = useState(null);
    const [searchQuery, setSearchQuery] = useState('');
    const [results, setResults] = useState(MOCK_RESULTS);
    const [loading, setLoading] = useState(false);
    const [viewMode, setViewMode] = useState('search'); // 'search' or 'citations'
    const [citationSourcePaper, setCitationSourcePaper] = useState(null);
    const [citationPage, setCitationPage] = useState(1);

    const [filterJournal, setFilterJournal] = useState('');
    const [sortBy, setSortBy] = useState('relevance');
    const [searchStatus, setSearchStatus] = useState('');
    const [currentEventSource, setCurrentEventSource] = useState(null);

    // Cleanup EventSource on unmount
    useEffect(() => {
        return () => {
            if (currentEventSource) {
                currentEventSource.close();
            }
        };
    }, [currentEventSource]);

    // 1. Calculate Journal Counts from current results
    const journalCounts = results.reduce((acc, paper) => {
        const j = paper.journal || 'Unknown Journal';
        acc[j] = (acc[j] || 0) + 1;
        return acc;
    }, {});

    // Sort journals by count descending
    const sortedJournals = Object.entries(journalCounts).sort((a, b) => b[1] - a[1]);

    // 2. Filter Results based on selection
    let computedResults = filterJournal
        ? results.filter(p => (p.journal || 'Unknown Journal') === filterJournal)
        : results;

    // 3. Sort Results
    if (sortBy === 'citations') {
        computedResults = [...computedResults].sort((a, b) => (b.citation_count || 0) - (a.citation_count || 0));
    }

    const filteredResults = computedResults;

    const loadMoreCitations = () => {
        if (citationSourcePaper) {
            fetchCitations(citationSourcePaper, citationPage + 1, true);
        }
    };

    const triggerSearch = async () => {
        setViewMode('search');
        setFilterJournal(''); // Reset filter on new search
        console.log("DEBUG: Triggering search for:", searchQuery);

        // Cleanup previous stream
        if (currentEventSource) {
            currentEventSource.close();
        }

        setLoading(true);
        setResults([]); // Clear results immediately
        setSearchStatus('Initializing search...'); // Initial status

        const backendUrl = `http://${window.location.hostname}:8081`;
        const streamUrl = `${backendUrl}/search/stream?q=${encodeURIComponent(searchQuery)}`;

        const evtSource = new EventSource(streamUrl);
        setCurrentEventSource(evtSource);

        evtSource.addEventListener('status', (e) => {
            const data = JSON.parse(e.data);
            setSearchStatus(data.message);
        });

        evtSource.addEventListener('result', (e) => {
            const data = JSON.parse(e.data);
            setResults(prev => {
                if (prev.some(p => p.id === data.paper.id)) return prev;
                return [...prev, data.paper];
            });
        });

        evtSource.addEventListener('done', (e) => {
            const data = JSON.parse(e.data);
            console.log("Search done. Total:", data.total_results);
            setLoading(false);
            setSearchStatus('');
            evtSource.close();
        });

        evtSource.addEventListener('error', (e) => {
            if (e.data) {
                // Application error from backend
                const data = JSON.parse(e.data);
                console.error("Stream App Error:", data.message);
                setSearchStatus(`Error: ${data.message}`);
            } else {
                // Connection error
                console.error("Stream Connection Error", e);
                // Don't necessarily stop, but usually it means end or network fail
                // For now, close it to avoid loops
                // setSearchStatus('Connection lost.');
            }
            // In many cases EventSource retries, but for our 'transactional' search, we might want to stop
            // unless it's a temp glitch. 
            // For now, we rely on 'done' to close. If error happens, we close.
            evtSource.close();
            setLoading(false);
        });
    };

    const fetchPaperDetails = async (paper) => {
        try {
            const backendUrl = `http://${window.location.hostname}:8081`;
            // Double encode the ID to handle slashes in DOIs safe through routers
            const encodedId = encodeURIComponent(encodeURIComponent(paper.id));
            const response = await fetch(`${backendUrl}/paper/${encodedId}/details`);
            if (response.ok) {
                const details = await response.json();
                setSelectedPaper(prev => ({
                    ...prev,
                    ...details,
                    abstract: details.abstract || (prev && prev.abstract) || paper.abstract
                }));
            } else {
                console.warn("Failed to fetch details, using summary data");
                setSelectedPaper(paper);
            }
        } catch (e) {
            console.error("Error fetching paper details:", e);
            setSelectedPaper(paper);
        }
    };

    // Fetch citations for a given paper
    const fetchCitations = async (paper, page = 1, append = false, pagesToFetch = 1) => {
        if (!paper) return;

        // Cleanup previous if any (though usually we wait)
        if (currentEventSource) {
            currentEventSource.close();
        }

        // Update UI state
        if (!append) {
            setLoading(true);
            setResults([]);
            setViewMode('citations');
            setFilterJournal(''); // Reset filter when switching to citations
            setCitationSourcePaper(paper);
            setCitationPage(1);
            setSearchStatus(pagesToFetch === -1 ? 'Starting full citation fetch...' : 'Starting citation fetch...');
        } else {
            setLoading(true); // Small loading indicator for append
            setSearchStatus('Loading more...');
        }

        try {
            console.log("DEBUG: Fetching citations for:", paper.id);
            const backendUrl = `http://${window.location.hostname}:8081`;
            // Double encode the ID for the citation endpoint
            const encodedId = encodeURIComponent(encodeURIComponent(paper.id));

            // Calculate start offset (API uses 0-based index)
            const start = (page - 1) * 10;

            const streamUrl = `${backendUrl}/citations/${encodedId}/stream?start=${start}&pages=${pagesToFetch}`;
            const evtSource = new EventSource(streamUrl);
            setCurrentEventSource(evtSource);

            evtSource.addEventListener('status', (e) => {
                const data = JSON.parse(e.data);
                setSearchStatus(data.message);
            });

            evtSource.addEventListener('result', (e) => {
                const data = JSON.parse(e.data);
                setResults(prev => {
                    // Check if already exists by ID
                    if (prev.some(p => p.id === data.paper.id)) {
                        return prev;
                    }
                    // Or check by title for very similar items? For now ID should be enough if backend is good
                    // But user specifically mentioned duplicates which implies same ID or very similar.
                    // The browser test showed identical DOIs. So checking ID is sufficient.
                    return [...prev, data.paper];
                });
            });

            evtSource.addEventListener('done', (e) => {
                setLoading(false);
                setSearchStatus('');
                if (append) {
                    setCitationPage(page);
                }
                evtSource.close();
            });

            evtSource.addEventListener('error', (e) => {
                console.error("Citation Stream Error", e);
                if (e.data) {
                    const data = JSON.parse(e.data);
                    setSearchStatus(`Error: ${data.message}`);
                }
                setLoading(false);
                evtSource.close();
            });

        } catch (e) {
            console.error("Error setting up citation stream:", e);
            setLoading(false);
        }
    };

    const handlePaperClick = (paper) => {
        // Optimistically set the paper first (shows summary info)
        setSelectedPaper(paper);
        // Then fetch full details (abstract, etc) - DISABLED to reduce connections
        // fetchPaperDetails(paper);
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter') {
            triggerSearch();
        }
    };

    const exportToCSV = () => {
        if (!filteredResults || filteredResults.length === 0) return;

        // Header
        const headers = ["ID", "Title", "Authors", "Journal", "Year", "Citations", "URL"];

        // Rows
        const rows = filteredResults.map(paper => {
            // Author Formatting Rule:
            // If > 3 authors: First, ..., SecondLast, Last
            let authorStr = '';
            if (Array.isArray(paper.authors)) {
                if (paper.authors.length > 3) {
                    const first = typeof paper.authors[0] === 'object' ? paper.authors[0].name : paper.authors[0];
                    const secondLast = typeof paper.authors[paper.authors.length - 2] === 'object' ? paper.authors[paper.authors.length - 2].name : paper.authors[paper.authors.length - 2];
                    const last = typeof paper.authors[paper.authors.length - 1] === 'object' ? paper.authors[paper.authors.length - 1].name : paper.authors[paper.authors.length - 1];
                    authorStr = `${first}, ..., ${secondLast}, ${last}`;
                } else {
                    authorStr = paper.authors.map(a => typeof a === 'object' ? a.name : a).join(', ');
                }
            } else {
                authorStr = paper.authors || '';
            }

            // Escape CSV fields (handle commas and quotes)
            const escape = (field) => {
                const str = String(field || '');
                if (str.includes(',') || str.includes('"') || str.includes('\n')) {
                    return `"${str.replace(/"/g, '""')}"`;
                }
                return str;
            };

            return [
                escape(paper.id),
                escape(paper.title),
                escape(authorStr),
                escape(paper.journal),
                escape(paper.year),
                escape(paper.citation_count),
                escape(paper.url)
            ].join(',');
        });

        const csvContent = [headers.join(','), ...rows].join('\n');
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");
        link.setAttribute("href", url);
        link.setAttribute("download", `citations_export_${new Date().toISOString().slice(0, 10)}.csv`);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    };



    const formatAuthors = (authors) => {
        if (!authors) return '';
        if (typeof authors === 'string') return authors;
        if (!Array.isArray(authors)) return '';

        const authorNames = authors.map(a => typeof a === 'object' ? a.name : a);

        if (authorNames.length <= 3) {
            return authorNames.join(', ');
        }

        const first = authorNames[0];
        const secondLast = authorNames[authorNames.length - 2];
        const last = authorNames[authorNames.length - 1];

        return `${first}, ..., ${secondLast}, ${last}`;
    };

    return (
        <div className="app-container" style={{ display: 'grid', gridTemplateColumns: '260px 1fr 500px', height: '100vh', overflow: 'hidden' }}>

            {/* LEFT SIDEBAR - FILTERS */}
            <aside style={{ borderRight: '1px solid var(--border-color)', padding: '20px', backgroundColor: 'var(--bg-panel)', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '30px' }}>
                    <div style={{ width: '32px', height: '32px', background: '#3b82f6', borderRadius: '6px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                        <span style={{ fontWeight: 'bold', color: 'white' }}>S</span>
                    </div>
                    <span style={{ fontSize: '1.2rem', fontWeight: '600' }}>Scilndex</span>
                </div>

                <div style={{ marginBottom: '20px' }}>
                    <div style={{ fontSize: '0.85rem', fontWeight: '600', color: 'var(--text-secondary)', marginBottom: '10px', textTransform: 'uppercase' }}>
                        Sort By
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                        <button
                            onClick={() => setSortBy('relevance')}
                            style={{
                                textAlign: 'left',
                                padding: '8px 12px',
                                borderRadius: '6px',
                                border: 'none',
                                cursor: 'pointer',
                                background: sortBy === 'relevance' ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                                color: sortBy === 'relevance' ? '#3b82f6' : 'var(--text-secondary)',
                                fontSize: '0.9rem'
                            }}
                        >
                            Relevance
                        </button>
                        <button
                            onClick={() => setSortBy('citations')}
                            style={{
                                textAlign: 'left',
                                padding: '8px 12px',
                                borderRadius: '6px',
                                border: 'none',
                                cursor: 'pointer',
                                background: sortBy === 'citations' ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                                color: sortBy === 'citations' ? '#3b82f6' : 'var(--text-secondary)',
                                fontSize: '0.9rem'
                            }}
                        >
                            Most Cited
                        </button>
                    </div>
                </div>

                <div style={{ marginBottom: '20px' }}>
                    <button
                        onClick={exportToCSV}
                        disabled={!filteredResults || filteredResults.length === 0}
                        style={{
                            width: '100%',
                            padding: '10px 12px',
                            borderRadius: '6px',
                            border: '1px solid var(--border-color)',
                            background: 'var(--bg-card)',
                            color: 'var(--text-primary)',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            gap: '8px',
                            opacity: (!filteredResults || filteredResults.length === 0) ? 0.5 : 1
                        }}
                    >
                        <span>Export CSV</span>
                    </button>
                </div>

                <div style={{ flex: 1, overflowY: 'auto', minHeight: 0 }}>
                    <div style={{ fontSize: '0.85rem', fontWeight: '600', color: 'var(--text-secondary)', marginBottom: '10px', textTransform: 'uppercase' }}>
                        Journals ({sortedJournals.length})
                    </div>

                    {filterJournal && (
                        <div
                            onClick={() => setFilterJournal('')}
                            style={{
                                padding: '8px 12px',
                                marginBottom: '10px',
                                borderRadius: '6px',
                                background: 'rgba(255, 100, 100, 0.1)',
                                color: 'var(--accent-orange)',
                                cursor: 'pointer',
                                fontSize: '0.9rem',
                                display: 'flex',
                                justifyContent: 'space-between'
                            }}>
                            <span>Clear Filter</span>
                            <span>×</span>
                        </div>
                    )}

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '5px' }}>
                        {sortedJournals.map(([journal, count]) => (
                            <div
                                key={journal}
                                onClick={() => setFilterJournal(journal)}
                                style={{
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    padding: '8px 12px',
                                    borderRadius: '6px',
                                    cursor: 'pointer',
                                    background: filterJournal === journal ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                                    color: filterJournal === journal ? '#3b82f6' : 'var(--text-secondary)',
                                    fontSize: '0.9rem'
                                }}
                                onMouseEnter={(e) => {
                                    if (filterJournal !== journal) e.currentTarget.style.background = 'var(--bg-card)';
                                    e.currentTarget.style.color = 'white';
                                }}
                                onMouseLeave={(e) => {
                                    if (filterJournal !== journal) {
                                        e.currentTarget.style.background = 'transparent';
                                        e.currentTarget.style.color = 'var(--text-secondary)';
                                    } else {
                                        e.currentTarget.style.color = '#3b82f6';
                                    }
                                }}
                            >
                                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginRight: '10px' }} title={journal}>
                                    {journal}
                                </span>
                                <span style={{ opacity: 0.7 }}>{count}</span>
                            </div>
                        ))}
                    </div>
                </div>
            </aside>

            {/* CENTER - SEARCH RESULTS */}
            <main style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '20px', overflow: 'hidden' }}>
                <header style={{ display: 'flex', alignItems: 'center', paddingBottom: '20px' }}>
                    {viewMode === 'citations' ? (
                        <div style={{ flex: 1, maxWidth: '800px', margin: '0 auto', display: 'flex', alignItems: 'center', gap: '15px' }}>
                            <button
                                onClick={() => {
                                    setViewMode('search');
                                    setResults([]); // Should ideally restore previous results
                                    setCitationSourcePaper(null);
                                    setFilterJournal('');
                                }}
                                style={{
                                    background: 'none',
                                    border: 'none',
                                    color: 'var(--text-secondary)',
                                    cursor: 'pointer',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '5px'
                                }}
                            >
                                <ArrowLeft size={18} /> Back
                            </button>
                            <h2 style={{ fontSize: '1.2rem', margin: 0 }}>
                                Citations for: <span style={{ color: 'var(--accent-neon)' }}>{citationSourcePaper?.title}</span>
                            </h2>
                        </div>
                    ) : (
                        <div style={{ position: 'relative', flex: 1, maxWidth: '800px', margin: '0 auto', display: 'flex', gap: '10px' }}>
                            <div style={{ position: 'relative', flex: 1 }}>
                                <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
                                <input
                                    type="text"
                                    placeholder="Search papers (or paste DOI)..."
                                    value={searchQuery}
                                    onChange={(e) => setSearchQuery(e.target.value)}
                                    onKeyDown={handleKeyDown}
                                    style={{
                                        width: '100%',
                                        padding: '12px 12px 12px 40px',
                                        borderRadius: '8px',
                                        border: '1px solid var(--border-color)',
                                        background: 'var(--bg-card)',
                                        color: 'white',
                                        outline: 'none',
                                        boxSizing: 'border-box'
                                    }}
                                />
                            </div>
                            <button
                                onClick={triggerSearch}
                                style={{
                                    padding: '0 20px',
                                    background: '#3b82f6',
                                    color: 'white',
                                    border: 'none',
                                    borderRadius: '8px',
                                    cursor: 'pointer',
                                    fontWeight: '600',
                                    flexShrink: 0
                                }}
                            >
                                Search
                            </button>
                        </div>
                    )}

                </header>

                <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                    {viewMode === 'citations' ? null : `${filteredResults.length} results found` + (filterJournal ? ` in ${filterJournal}` : '')}
                    {loading && <span style={{ marginLeft: '10px', color: 'var(--accent-neon)' }}>{searchStatus} <span className="animate-pulse">...</span></span>}
                </div>

                <div className="results-list" style={{ flex: 1, overflowY: 'auto', minHeight: 0 }}>
                    {filteredResults.map(paper => (
                        <div
                            key={paper.id}
                            onClick={() => handlePaperClick(paper)}
                            style={{
                                padding: '20px',
                                marginBottom: '10px',
                                borderRadius: '10px',
                                background: selectedPaper?.id === paper.id ? '#1f1f1f' : 'transparent',
                                border: selectedPaper?.id === paper.id ? '1px solid #333' : '1px solid transparent', // subtle highlight
                                cursor: 'pointer'
                            }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                                <h3 style={{ margin: 0, fontSize: '1.1rem', flex: 1, paddingRight: '15px' }}>{paper.title}</h3>
                                <div style={{
                                    textAlign: 'right',
                                    flexShrink: 0,
                                    color: 'var(--text-primary)'
                                }}>
                                    <div style={{ fontSize: '1.2rem', fontWeight: 'bold' }}>{paper.citation_count}</div>
                                    <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Citations</div>
                                </div>
                            </div>
                            <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '8px' }}>
                                {formatAuthors(paper.authors)}
                            </div>
                            <div style={{ display: 'flex', gap: '15px', fontSize: '0.85rem', color: '#666' }}>
                                <span>{paper.journal || 'Journal'}</span>
                                <span>• {paper.year || 'N/A'}</span>
                                {paper.url && (
                                    <a href={paper.url} target="_blank" rel="noopener noreferrer" onClick={(e) => e.stopPropagation()} style={{ display: 'flex', alignItems: 'center', gap: '4px', color: 'var(--accent-neon)', textDecoration: 'none' }}>
                                        <ExternalLink size={12} /> Source
                                    </a>
                                )}
                            </div>
                        </div>
                    ))}
                    {viewMode === 'citations' && !loading && (
                        <div style={{ display: 'flex', gap: '10px', justifyContent: 'center', margin: '20px auto' }}>
                            <button
                                onClick={loadMoreCitations}
                                disabled={loading}
                                style={{
                                    padding: '10px 20px',
                                    background: '#222', border: '1px solid #333', color: 'white', borderRadius: '6px', cursor: 'pointer'
                                }}
                            >
                                Load Next Page
                            </button>
                            <button
                                onClick={() => fetchCitations(citationSourcePaper, 1, false, -1)}
                                disabled={loading}
                                style={{
                                    padding: '10px 20px',
                                    background: 'var(--accent-neon)',
                                    border: 'none',
                                    color: 'black',
                                    borderRadius: '6px',
                                    cursor: 'pointer',
                                    fontWeight: 'bold',
                                    opacity: loading ? 0.6 : 1,
                                    pointerEvents: loading ? 'none' : 'auto'
                                }}
                            >
                                {loading ? 'Fetching...' : 'Fetch ALL Results'}
                            </button>
                        </div>
                    )}
                </div>
            </main>

            {/* RIGHT SIDEBAR - DETAILS */}
            <aside style={{ borderLeft: '1px solid var(--border-color)', padding: '20px', backgroundColor: 'var(--bg-panel)', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                {selectedPaper ? (
                    <>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                            <h2 style={{ fontSize: '1rem', color: 'var(--text-secondary)', margin: 0 }}>Paper Details</h2>
                            <button style={{ color: 'var(--text-secondary)' }} onClick={() => setSelectedPaper(null)}>×</button>
                        </div>

                        <div style={{ flex: 1, overflowY: 'auto', paddingRight: '5px', minHeight: 0 }}>



                            <h1 style={{ fontSize: '1.4rem', lineHeight: '1.4', marginBottom: '10px' }}>
                                {selectedPaper.title}
                            </h1>
                            {selectedPaper.url && (
                                <a href={selectedPaper.url} target="_blank" rel="noopener noreferrer" style={{ display: 'inline-flex', alignItems: 'center', gap: '5px', color: 'var(--accent-neon)', textDecoration: 'none', fontSize: '0.9rem', marginBottom: '20px' }}>
                                    <ExternalLink size={14} /> View on Publisher Site
                                </a>
                            )}

                            <div className="meta-group" style={{ marginBottom: '25px' }}>
                                <div style={{ display: 'flex', gap: '10px', marginBottom: '15px' }}>
                                    <div style={{ color: 'var(--text-secondary)' }}>Authors</div>
                                    <div style={{ flex: 1 }}>{formatAuthors(selectedPaper.authors)}</div>
                                </div>
                                <div style={{ display: 'flex', gap: '10px', marginBottom: '15px' }}>
                                    <div style={{ color: 'var(--text-secondary)' }}>Journal</div>
                                    <div style={{ flex: 1 }}>{selectedPaper.journal}</div>
                                </div>
                                <div style={{ display: 'flex', gap: '10px', marginBottom: '15px' }}>
                                    <div style={{ color: 'var(--text-secondary)' }}>Year</div>
                                    <div style={{ flex: 1 }}>{selectedPaper.year}</div>
                                </div>
                            </div>

                            <div style={{
                                background: loading ? '#2a2a2a' : 'var(--bg-card)',
                                padding: '20px',
                                borderRadius: '12px',
                                marginBottom: '25px',
                                display: 'flex',
                                justifyContent: 'space-around',
                                transition: 'background 0.3s ease, opacity 0.3s ease',
                                opacity: loading ? 0.7 : 1,
                                pointerEvents: loading ? 'none' : 'auto'
                            }}>
                                <div style={{ textAlign: 'center', cursor: 'pointer', borderBottom: '1px dashed var(--text-secondary)', paddingBottom: '5px' }} onClick={() => fetchCitations(selectedPaper)} title="View citing papers">
                                    <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>
                                        {loading ? <span className="animate-pulse">...</span> : selectedPaper.citation_count}
                                    </div>
                                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                                        {loading ? 'Loading...' : 'Citations ↗'}
                                    </div>
                                </div>
                            </div>

                            <h3 style={{ fontSize: '1rem', marginBottom: '10px' }}>Abstract</h3>
                            <p style={{ color: 'var(--text-secondary)', lineHeight: '1.6', fontSize: '0.9rem' }}>
                                {selectedPaper.abstract || 'No abstract available.'}
                            </p>
                        </div>

                    </>
                ) : (
                    <div className="flex-center" style={{ height: '100%', color: 'var(--text-secondary)' }}>Select a paper to view details</div>
                )}
            </aside>
        </div>
    )
}

export default App
