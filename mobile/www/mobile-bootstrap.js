(function () {
  'use strict';

  const apiBase = 'https://ai-pantry-analyzer.onrender.com';
  document.documentElement.classList.add('mobile-app');
  window.NutriCraftMobile = {apiBase};

  // Google and Apple require native OAuth callbacks. Email/password remains
  // available while those native providers are added in the next milestone.
  const googleButton = document.getElementById('auth-google');
  if (googleButton) googleButton.hidden = true;

  async function configureAccounts() {
    const configNode = document.getElementById('auth-config');
    try {
      const response = await fetch(`${apiBase}/api/mobile-config`, {cache: 'no-store'});
      if (!response.ok) throw new Error('Account configuration is unavailable.');
      const config = await response.json();
      configNode.dataset.url = typeof config.supabase_url === 'string' ? config.supabase_url : '';
      configNode.dataset.key = typeof config.supabase_anon_key === 'string' ? config.supabase_anon_key : '';
    } catch (error) {
      console.warn('Mobile account configuration failed:', error.message);
    } finally {
      const script = document.createElement('script');
      script.src = './auth.js';
      document.body.append(script);
    }
  }

  configureAccounts();
})();
