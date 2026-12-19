(function () {
  'use strict';

  const apiBase = 'https://ai-pantry-analyzer.onrender.com';
  document.documentElement.classList.add('mobile-app');
  window.NutriCraftMobile = {apiBase};

  // Google and Apple require native OAuth callbacks. Email/password remains
  // available while those native providers are added in the next milestone.
  const googleButton = document.getElementById('auth-google');
  if (googleButton) googleButton.hidden = true;

  function showPhotoError(message) {
    const status = document.getElementById('photo-status');
    if (status) status.textContent = message;
    window.NutriCraft?.notify(message);
  }

  function isCancellation(error) {
    return /cancel|canceled|cancelled/i.test(`${error?.code || ''} ${error?.message || ''}`);
  }

  async function resultToFile(result) {
    const path = result?.webPath || (result?.uri && window.Capacitor?.convertFileSrc(result.uri));
    if (!path) throw new Error('The selected photo could not be opened.');
    const response = await fetch(path);
    if (!response.ok) throw new Error('The selected photo could not be read.');
    const source = await response.blob();
    const type = source.type === 'image/png' || source.type === 'image/webp' ? source.type : 'image/jpeg';
    const extension = type === 'image/png' ? 'png' : type === 'image/webp' ? 'webp' : 'jpg';
    return new File([source], `pantry-${Date.now()}.${extension}`, {type});
  }

  async function useNativePhoto(result) {
    const input = document.getElementById('pantry_image');
    if (!input || !result) return;
    const transfer = new DataTransfer();
    transfer.items.add(await resultToFile(result));
    input.files = transfer.files;
    input.dispatchEvent(new Event('change', {bubbles: true}));
  }

  function configureNativePhotos() {
    const camera = window.Capacitor?.Plugins?.Camera;
    const takeButton = document.getElementById('mobile-take-photo');
    const chooseButton = document.getElementById('mobile-choose-photo');
    const input = document.getElementById('pantry_image');
    if (!takeButton || !chooseButton || !input) return;

    if (!camera) {
      takeButton.hidden = true;
      chooseButton.hidden = true;
      input.classList.add('mobile-photo-input-fallback');
      return;
    }

    const photoOptions = {
      quality: 82,
      targetWidth: 1600,
      targetHeight: 1600,
      correctOrientation: true,
      editable: 'no'
    };

    takeButton.addEventListener('click', async () => {
      takeButton.disabled = true;
      try {
        const result = await camera.takePhoto({...photoOptions, encodingType: 0, saveToGallery: false});
        await useNativePhoto(result);
      } catch (error) {
        if (!isCancellation(error)) showPhotoError('Camera access failed. Check NutriCraft camera permission in Settings.');
      } finally {
        takeButton.disabled = false;
      }
    });

    chooseButton.addEventListener('click', async () => {
      chooseButton.disabled = true;
      try {
        const {results = []} = await camera.chooseFromGallery({
          ...photoOptions,
          mediaType: 0,
          allowMultipleSelection: false,
          limit: 1
        });
        await useNativePhoto(results[0]);
      } catch (error) {
        if (!isCancellation(error)) showPhotoError('Photo access failed. Check NutriCraft photo permission in Settings.');
      } finally {
        chooseButton.disabled = false;
      }
    });
  }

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

  configureNativePhotos();
  configureAccounts();
})();
