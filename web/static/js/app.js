(() => {
  const select = document.getElementById('device_type');
  const screen = document.getElementById('screen_inches');
  if (!select || !screen) return;
  const sync = () => {
    const isLaptop = select.value === 'laptop';
    const block = document.getElementById('screen-field');
    if (block) block.style.opacity = isLaptop ? '1' : '.46';
    screen.readOnly = !isLaptop;
    if (!isLaptop) screen.value = '0';
    if (isLaptop && Number(screen.value) < 10) screen.value = '15.6';
  };
  select.addEventListener('change', sync);
  sync();
})();
