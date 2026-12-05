import { createRoot } from 'react-dom/client'
import { PublicInquiry } from './PublicInquiry'
import { StaffWorkspace } from './StaffWorkspace'
import './styles.css'

const staffPage = window.location.pathname.startsWith('/staff')

function App() {
  return <>
    <a className="skip" href="#main">Skip to content</a>
    <header className="site-header">
      <div className="header-content">
        <a className="wordmark" href="/">Partnership Hub</a>
        <span className="brand-name">Heirs of Afrika</span>
        <nav aria-label="Main">
          <a href="/" aria-current={staffPage ? undefined : 'page'}>Sponsor inquiry</a>
          <a href="/staff" aria-current={staffPage ? 'page' : undefined}>Staff workspace</a>
        </nav>
      </div>
    </header>
    {staffPage ? <StaffWorkspace /> : <PublicInquiry />}
    <footer className="site-footer">Heirs of Afrika Partnership Hub · Private portfolio demo</footer>
  </>
}

const root = document.getElementById('root')
if (root) createRoot(root).render(<App />)
