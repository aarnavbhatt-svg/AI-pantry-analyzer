(function () {
  'use strict';

  const $ = id => document.getElementById(id);
  const configNode = document.getElementById('auth-config');
  const config = {
    url: configNode?.dataset.url || '',
    key: configNode?.dataset.key || ''
  };
  const ui = {
    dialog: $('auth-dialog'), button: $('account-button'), signout: $('account-signout'),
    status: $('account-status'), close: $('auth-close'), form: $('auth-form'),
    google: $('auth-google'), message: $('auth-message'), submit: $('auth-submit'),
    email: $('auth-email'), password: $('auth-password'), username: $('auth-username'),
    usernameField: $('auth-username-field'), forgot: $('auth-forgot'), modeLinks: [...document.querySelectorAll('[data-auth-mode]')],
    formView: $('auth-form-view'), importView: $('auth-import-view'), importText: $('auth-import-text'),
    importPlans: $('auth-import-plans'), skipImport: $('auth-skip-import'), resetView: $('auth-reset-view'),
    resetPassword: $('auth-new-password'), resetSubmit: $('auth-reset-submit'), accountView: $('auth-account-view'),
    accountIdentity: $('auth-account-identity'), deleteStart: $('auth-delete-start'), deleteConfirm: $('auth-delete-confirm'),
    deleteConfirmButton: $('auth-delete-confirm-button'), deleteCancel: $('auth-delete-cancel'), deleteMessage: $('auth-delete-message')
  };
  let client = null, session = null, profile = null, mode = 'signin', busy = false, pendingImport = [];

  const configured = /^https:\/\/.+\.supabase\.co\/?$/.test(config.url) && config.key.length > 20;

  function setMessage(text, error = false) {
    ui.message.textContent = text || '';
    ui.message.classList.toggle('hidden', !text);
    ui.message.classList.toggle('error', Boolean(error));
    if (text && ui.dialog.open) ui.message.scrollIntoView({block:'nearest'});
  }

  function setBusy(next) {
    busy = next;
    ui.form.setAttribute('aria-busy', String(next));
    for (const control of [ui.submit, ui.google, ui.forgot, ...ui.modeLinks, ui.resetSubmit, ui.deleteStart, ui.deleteConfirmButton, ui.deleteCancel]) if (control) control.disabled = next;
  }

  function setMode(next) {
    mode = next;
    ui.form.hidden = false;
    document.querySelector('.auth-divider').hidden = ui.google.hidden;
    showUsernameError('');
    setMessage('');
    ui.usernameField.classList.toggle('hidden', next !== 'signup');
    ui.forgot.classList.toggle('hidden', next !== 'signin');
    if (!client) setMessage('Sign-in is unavailable here. You can still continue as a guest.', true);
    ui.password.autocomplete = next === 'signup' ? 'new-password' : 'current-password';
    ui.submit.textContent = next === 'signup' ? 'Create my account' : 'Sign in';
    $('auth-heading').textContent = next === 'signup' ? 'Create account' : 'Sign in';
    ui.username.disabled = next !== 'signup';
    ui.username.required = next === 'signup';
    ui.modeLinks.forEach(link => link.parentElement.hidden = link.dataset.authMode === next);
    ui.password.type = 'password';
    $('reveal').textContent = 'Show';
    ui.dialog.scrollTop = 0;
  }

  function showForm() {
    ui.dialog.setAttribute('aria-labelledby', 'auth-heading');
    ui.formView.classList.remove('hidden');
    ui.importView.classList.add('hidden');
    ui.resetView.classList.add('hidden');
    ui.accountView.classList.add('hidden');
  }

  function showAccount() {
    ui.dialog.setAttribute('aria-labelledby', 'auth-title');
    ui.formView.classList.add('hidden');
    ui.importView.classList.add('hidden');
    ui.resetView.classList.add('hidden');
    ui.accountView.classList.remove('hidden');
    ui.dialog.scrollTop = 0;
    ui.accountIdentity.textContent = profile?.username ? `@${profile.username} · ${session.user.email || 'Signed in'}` : session.user.email || 'Signed in';
    ui.deleteStart.classList.remove('hidden');
    ui.deleteConfirm.classList.add('hidden');
    ui.deleteMessage.textContent = '';
    ui.deleteMessage.classList.add('hidden');
    ui.deleteMessage.classList.remove('error');
  }

  function openDialog(nextMode = 'signin') {
    if (session?.user) {
      showAccount();
      ui.dialog.showModal();
      return;
    }
    showForm();
    setMode(nextMode);

    ui.dialog.showModal();
    $('auth-heading').focus({preventScroll: true});
  }

  function closeDialog(force = false) {
    if ((force || !busy) && ui.dialog.open) ui.dialog.close();
  }

  function usernameValid(value) {
    return /^[A-Za-z0-9_]{3,24}$/.test(value);
  }

  function showUsernameError(message) {
    $('username-error').textContent = message;
    ui.username.setAttribute('aria-invalid', String(Boolean(message)));
  }

  function validateUsername() {
    const value = ui.username.value;
    showUsernameError(usernameValid(value) ? '' : !value ? 'Enter a username.' :
      /[^A-Za-z0-9_]/.test(value) ? 'Use only A–Z, a–z, 0–9 or underscores.' :
      'Choose a username between 3 and 24 characters.');
  }

  ui.username.addEventListener('invalid', event => {
    event.preventDefault();
    validateUsername();
    ui.username.focus();
  });
  ui.username.addEventListener('blur', () => {
    if (ui.username.value && !usernameValid(ui.username.value)) validateUsername();
  });
  ui.username.addEventListener('input', () => {
    if ($('username-error').textContent) validateUsername();
  });

  function showSignupOptions() {
    ui.form.hidden = true;
    document.querySelector('.auth-divider').hidden = true;
    setMessage('If a confirmation email arrives, follow its link to verify your address. If you already have an account, use your original sign-in method.');
  }

  function errorText(error) {
    const message = error?.message || 'Something went wrong. Please try again.';
    if (/invalid login credentials/i.test(message)) return 'The email or password is incorrect.';
    if (error?.status === 429) return 'Too many requests. Please wait a few minutes before trying again.';
    if (/password/i.test(message) && /characters/i.test(message)) return 'Use a password with at least 8 characters.';
    return message;
  }

  async function fetchProfile() {
    if (!session?.user) return null;
    const {data, error} = await client.from('profiles').select('username').eq('id', session.user.id).maybeSingle();
    if (error) console.warn('Unable to load profile:', error.message);
    return data || null;
  }

  function updateAccountUI() {
    window.dispatchEvent(new CustomEvent('alpaka-account', {
      detail: {signedIn: Boolean(session?.user), username: session?.user && profile?.username}
    }));
    if (!session?.user) {
      profile = null;
      ui.status.textContent = 'No account needed';
      ui.button.textContent = 'Sign in';
      ui.button.removeAttribute('title');
      ui.signout.classList.add('hidden');
      window.NutriCraft?.showGuestPlans();
      return;
    }
    const label = profile?.username ? `@${profile.username}` : session.user.email || 'Your account';
    ui.status.textContent = 'Saved across devices';
    ui.button.textContent = label;
    ui.button.title = 'Account signed in';
    ui.signout.classList.remove('hidden');
  }

  function validCloudPlan(item) {
    return item && typeof item === 'object' && typeof item.id === 'string' && item.plan && item.prefs && Array.isArray(item.checked);
  }

  async function loadCloudPlans() {
    if (!session?.user) return [];
    const {data, error} = await client.from('plans').select('payload').order('created_at', {ascending: false}).limit(8);
    if (error) {
      window.NutriCraft?.notify('Your account is signed in, but saved plans could not be loaded.');
      return [];
    }
    const plans = (data || []).map(row => row.payload).filter(validCloudPlan);
    window.NutriCraft?.setSavedPlans(plans);
    return plans;
  }

  async function showImportPromptIfNeeded(cloudPlans = []) {
    const guestPlans = window.NutriCraft?.getGuestPlans() || [];
    if (!guestPlans.length || !session?.user) return;
    const cloudIds = new Set(cloudPlans.map(plan => plan.id));
    pendingImport = guestPlans.filter(plan => !cloudIds.has(plan.id)).slice(0, Math.max(0, 8 - cloudPlans.length));
    if (!pendingImport.length) return;
    const promptKey = `nutricraft.import-prompt.${session.user.id}`;
    if (sessionStorage.getItem(promptKey)) return;
    sessionStorage.setItem(promptKey, 'shown');
    ui.dialog.setAttribute('aria-labelledby', 'auth-title');
    ui.formView.classList.add('hidden');
    ui.resetView.classList.add('hidden');
    ui.accountView.classList.add('hidden');
    ui.importView.classList.remove('hidden');
    ui.importText.textContent = `We found ${pendingImport.length} ${pendingImport.length === 1 ? 'plan' : 'plans'} saved on this device. Move ${pendingImport.length === 1 ? 'it' : 'them'} into your account?`;
    if (!ui.dialog.open) ui.dialog.showModal();
  }

  async function finishSession(nextSession) {
    session = nextSession;
    if (!session) {
      updateAccountUI();
      return;
    }
    profile = await fetchProfile();
    updateAccountUI();
    const cloudPlans = await loadCloudPlans();
    await showImportPromptIfNeeded(cloudPlans);
  }

  async function savePlan(plan) {
    if (!session?.user) return false;
    const row = {id: String(plan.id), user_id: session.user.id, payload: plan, created_at: plan.created || new Date().toISOString()};
    const {error} = await client.from('plans').upsert(row, {onConflict: 'user_id,id'});
    if (error) {
      window.NutriCraft?.notify('This plan could not be saved to your account. Please try again.');
      return false;
    }
    return true;
  }

  async function removePlan(id) {
    if (!session?.user) return false;
    const {error} = await client.from('plans').delete().eq('id', String(id));
    if (error) {
      window.NutriCraft?.notify('This plan could not be removed from your account.');
      return false;
    }
    return true;
  }

  window.NutriCraftAccount = {
    isSignedIn: () => Boolean(session?.user),
    savePlan,
    removePlan
  };

  ui.button.addEventListener('click', () => openDialog('signin'));
  ui.close.addEventListener('click', () => closeDialog());
  ui.dialog.addEventListener('click', event => { if (event.target === ui.dialog) closeDialog(); });
  ui.dialog.addEventListener('cancel', event => { if (busy) event.preventDefault(); });
  ui.modeLinks.forEach(link => link.addEventListener('click', () => {
    if (busy) return;
    setMode(link.dataset.authMode);
    $('auth-heading').focus({preventScroll: true});
  }));

  ui.form.addEventListener('submit', async event => {
    event.preventDefault();
    if (!client || busy) return;
    const email = ui.email.value.trim(), password = ui.password.value;
    if (!email || password.length < 8) {
      setMessage('Enter a valid email and a password with at least 8 characters.', true);
      return;
    }
    setBusy(true); setMessage('');
    try {
      if (mode === 'signup') {
        const username = ui.username.value;
        if (!usernameValid(username)) { validateUsername(); ui.username.focus(); return; }
        const {data: available, error: availabilityError} = await client.rpc('is_username_available', {candidate: username});
        if (availabilityError) throw availabilityError;
        if (!available) {
          showUsernameError('That username is taken. Please choose another.');
          ui.username.focus();
          return;
        }
        const {data, error} = await client.auth.signUp({email, password, options: {data: {username}}});
        if (error?.code === 'user_already_exists' || /user already registered/i.test(error?.message || '')) return showSignupOptions();
        if (error) throw error;
        if (!data.session) return showSignupOptions();
        closeDialog(true);
      } else {
        const {error} = await client.auth.signInWithPassword({email, password});
        if (error) throw error;
        closeDialog(true);
      }
    } catch (error) {
      setMessage(errorText(error), true);
    } finally {
      setBusy(false);
    }
  });

  $('auth-guest').onclick = () => {
    if (busy) return;
    closeDialog();
    if (document.body.dataset.mode === 'welcome') $('guest').click();
    else navigate('planner');
  };

  ui.google.addEventListener('click', async () => {
    if (!client || busy) return;
    setBusy(true); setMessage('');
    const {error} = await client.auth.signInWithOAuth({provider: 'google', options: {redirectTo: `${location.origin}/`}});
    if (error) { setMessage(errorText(error), true); setBusy(false); }
  });

  ui.forgot.addEventListener('click', async () => {
    if (!client || busy) return;
    const email = ui.email.value.trim();
    if (!email) { setMessage('Enter your email address first.', true); ui.email.focus(); return; }
    setBusy(true);
    const {error} = await client.auth.resetPasswordForEmail(email, {redirectTo: `${location.origin}/?reset=1`});
    setBusy(false);
    setMessage(error ? errorText(error) : 'If you receive a password reset email, follow its instructions.', Boolean(error));
  });

  ui.resetSubmit.addEventListener('click', async () => {
    if (busy || ui.resetPassword.value.length < 8) {
      $('auth-reset-message').textContent = 'Use a password with at least 8 characters.';
      return;
    }
    setBusy(true);
    const {error} = await client.auth.updateUser({password: ui.resetPassword.value});
    setBusy(false);
    if (error) { $('auth-reset-message').textContent = errorText(error); return; }
    history.replaceState({}, '', '/');
    closeDialog();
    window.NutriCraft?.notify('Your password has been updated.');
  });

  ui.importPlans.addEventListener('click', async () => {
    if (!session?.user || busy) return;
    setBusy(true);
    const plans = pendingImport;
    const rows = plans.map(plan => ({id: String(plan.id), user_id: session.user.id, payload: plan, created_at: plan.created || new Date().toISOString()}));
    const {error} = rows.length ? await client.from('plans').upsert(rows, {onConflict: 'user_id,id'}) : {error: null};
    setBusy(false);
    if (error) { ui.importText.textContent = 'Those plans could not be imported. They are still safe on this device.'; return; }
    window.NutriCraft?.clearGuestPlans();
    await loadCloudPlans();
    closeDialog();
    window.NutriCraft?.notify('Your saved plans are now in your account.');
  });

  ui.skipImport.addEventListener('click', closeDialog);
  ui.deleteStart.addEventListener('click', () => {
    ui.deleteConfirm.classList.remove('hidden');
    ui.deleteStart.classList.add('hidden');
    ui.deleteConfirmButton.focus();
  });
  ui.deleteCancel.addEventListener('click', () => {
    ui.deleteConfirm.classList.add('hidden');
    ui.deleteStart.classList.remove('hidden');
    ui.deleteStart.focus();
  });
  ui.deleteConfirmButton.addEventListener('click', async () => {
    if (!client || !session?.user || busy) return;
    setBusy(true);
    ui.deleteMessage.textContent = '';
    ui.deleteMessage.classList.add('hidden');
    const {error} = await client.rpc('delete_own_account');
    if (error) {
      ui.deleteMessage.textContent = 'Your account could not be deleted. Please try again.';
      ui.deleteMessage.classList.remove('hidden');
      ui.deleteMessage.classList.add('error');
      setBusy(false);
      return;
    }
    await client.auth.signOut({scope: 'local'});
    session = null;
    profile = null;
    setBusy(false);
    updateAccountUI();
    closeDialog(true);
    window.NutriCraft?.notify('Your account and saved plans were permanently deleted.');
  });
  ui.signout.addEventListener('click', async () => {
    if (!client || busy) return;
    setBusy(true);
    const {error} = await client.auth.signOut();
    setBusy(false);
    if (error) window.NutriCraft?.notify('Sign out failed. Please try again.');
    else window.NutriCraft?.notify('Signed out. Guest plans on this device are still available.');
  });

  // Supabase must consume an OAuth/recovery callback before its credentials
  // are removed. Scrub only auth-token fragments, not ordinary page anchors.
  function clearAuthCallbackFragment() {
    const params = new URLSearchParams(location.hash.slice(1));
    if (!['access_token', 'refresh_token', 'provider_token', 'provider_refresh_token'].some(key => params.has(key))) return;
    const cleanUrl = location.pathname + location.search;
    try {
      history.replaceState(history.state, '', cleanUrl);
    } catch {
      // Same-origin replacement also clears the current history entry.
      location.replace(cleanUrl);
    }
  }

  async function initialize() {
    if (!configured || !window.supabase?.createClient) {
      clearAuthCallbackFragment();
      ui.google.hidden = ui.submit.disabled = ui.forgot.hidden = true;
      document.querySelector('.auth-divider').hidden = true;
      return;
    }
    client = window.supabase.createClient(config.url, config.key, {
      auth: {persistSession: true, autoRefreshToken: true, detectSessionInUrl: true}
    });
    let initialSession;
    try {
      const {data, error} = await client.auth.getSession();
      if (error) throw new Error('Unable to initialize account session.');
      initialSession = data?.session ?? null;
    } finally {
      clearAuthCallbackFragment();
    }
    await finishSession(initialSession);
    client.auth.onAuthStateChange((event, nextSession) => {
      setTimeout(async () => {
        if (event === 'PASSWORD_RECOVERY') {
          session = nextSession;
          ui.dialog.setAttribute('aria-labelledby', 'auth-title');
          ui.formView.classList.add('hidden'); ui.importView.classList.add('hidden'); ui.accountView.classList.add('hidden'); ui.resetView.classList.remove('hidden');
          if (!ui.dialog.open) ui.dialog.showModal();
          ui.resetPassword.focus();
          return;
        }
        await finishSession(nextSession);
      }, 0);
    });
  }

  initialize().catch(error => {
    clearAuthCallbackFragment();
    console.warn('Account initialization failed. Please sign in again.');
    ui.button.title = 'Account sign-in is temporarily unavailable.';
  });
})();
