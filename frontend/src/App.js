// Main React component for Smart Practice Telegram Mini App

import React, { useState, useEffect } from 'react';
import './styles.css';

const App = () => {
  const [user, setUser] = useState(null);
  const [activeTab, setActiveTab] = useState('feed');
  const [vacancies, setVacancies] = useState([]);
  
  // Initialize the app
  useEffect(() => {
    // Check if we're in Telegram Web App
    if (window.Telegram?.WebApp) {
      window.Telegram.WebApp.ready();
      
      // Get user data from Telegram
      const tgUser = window.Telegram.WebApp.initDataUnsafe?.user;
      if (tgUser) {
        setUser(tgUser);
      }
    }
    
    // Load vacancies from API
    fetch('/api/vacancies')
      .then(response => response.json())
      .then(data => setVacancies(data))
      .catch(error => console.error('Error loading vacancies:', error));
  }, []);

  // Render different views based on active tab
  const renderView = () => {
    switch(activeTab) {
      case 'feed':
        return <VacancyFeed vacancies={vacancies} />;
      case 'profile':
        return <UserProfile user={user} />;
      case 'applications':
        return <ApplicationsList />;
      default:
        return <VacancyFeed vacancies={vacancies} />;
    }
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>Smart Practice</h1>
        <p>Платформа для поиска практики</p>
      </header>
      
      <main className="app-main">
        {renderView()}
      </main>
      
      <nav className="app-nav">
        <button 
          className={activeTab === 'feed' ? 'active' : ''}
          onClick={() => setActiveTab('feed')}
        >
          Лента
        </button>
        <button 
          className={activeTab === 'applications' ? 'active' : ''}
          onClick={() => setActiveTab('applications')}
        >
          Мои заявки
        </button>
        <button 
          className={activeTab === 'profile' ? 'active' : ''}
          onClick={() => setActiveTab('profile')}
        >
          Профиль
        </button>
      </nav>
    </div>
  );
};

// Component for displaying job vacancies feed
const VacancyFeed = ({ vacancies }) => {
  return (
    <div className="vacancy-feed">
      <h2>Доступные вакансии</h2>
      {vacancies.length > 0 ? (
        <div className="vacancies-list">
          {vacancies.map(vacancy => (
            <VacancyCard key={vacancy.id} vacancy={vacancy} />
          ))}
        </div>
      ) : (
        <p>В настоящее время нет доступных вакансий.</p>
      )}
    </div>
  );
};

// Component for individual vacancy card
const VacancyCard = ({ vacancy }) => {
  const [applied, setApplied] = useState(false);

  const handleApply = () => {
    // Apply for the vacancy
    fetch('/api/applications', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        vacancyId: vacancy.id,
        coverLetter: ''
      })
    })
    .then(response => response.json())
    .then(data => {
      setApplied(true);
      alert('Заявка успешно отправлена!');
    })
    .catch(error => {
      console.error('Error applying for vacancy:', error);
      alert('Ошибка при отправке заявки');
    });
  };

  return (
    <div className="vacancy-card">
      <h3>{vacancy.title}</h3>
      <p className="company">{vacancy.company}</p>
      <p className="description">{vacancy.description}</p>
      <p className="compensation">Вознаграждение: {vacancy.compensation} руб.</p>
      <p className="requirements">Требования: {vacancy.requirements}</p>
      <button 
        className={`apply-button ${applied ? 'applied' : ''}`}
        onClick={handleApply}
        disabled={applied}
      >
        {applied ? 'Заявка отправлена' : 'Подать заявку'}
      </button>
    </div>
  );
};

// Component for user profile
const UserProfile = ({ user }) => {
  return (
    <div className="profile">
      <h2>Мой профиль</h2>
      {user ? (
        <div>
          <p><strong>Имя:</strong> {user.first_name} {user.last_name}</p>
          <p><strong>ID:</strong> {user.id}</p>
          <p><strong>Username:</strong> @{user.username}</p>
        </div>
      ) : (
        <p>Информация о пользователе недоступна</p>
      )}
      <div className="profile-section">
        <h3>Мои навыки</h3>
        <SkillsSection />
      </div>
    </div>
  );
};

// Component for managing skills
const SkillsSection = () => {
  const [skills, setSkills] = useState([
    { id: 1, name: 'JavaScript', level: 4 },
    { id: 2, name: 'Python', level: 3 },
  ]);

  return (
    <div className="skills-section">
      <ul>
        {skills.map(skill => (
          <li key={skill.id}>
            <span>{skill.name}</span>
            <span>Уровень: {skill.level}</span>
          </li>
        ))}
      </ul>
      <button>Добавить навык</button>
    </div>
  );
};

// Component for listing applications
const ApplicationsList = () => {
  const [applications, setApplications] = useState([
    { id: 1, vacancyTitle: 'Backend Developer', status: 'pending' },
    { id: 2, vacancyTitle: 'Frontend Developer', status: 'approved' },
  ]);

  return (
    <div className="applications-list">
      <h2>Мои заявки</h2>
      {applications.length > 0 ? (
        <ul>
          {applications.map(application => (
            <li key={application.id} className={`application-item ${application.status}`}>
              <p>{application.vacancyTitle}</p>
              <span className="status">{application.status}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p>У вас пока нет поданных заявок.</p>
      )}
    </div>
  );
};

export default App;