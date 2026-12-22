
                                                (() => {
                                                    const anchorScript = document.currentScript;
                                                    const container = anchorScript.closest('.bebe-container') || anchorScript.parentElement;
                                                    function loadForm() {
                                                        const script = document.createElement('script');
                                                        script.src = "https://fs2.formsite.com/include/form/embedManager.js?1919401971";
                                                        script.async = true;
                                                        script.addEventListener('load', () => {
                                                            if (!window.EmbedManager || typeof EmbedManager.embed !== 'function') return;
                                                            EmbedManager.embed({
                                                                key: "https://fs2.formsite.com/res/showFormEmbed?EParam=m_OmK8apOTAL-J4kjDS9NNt7h1SghSJ6&1919401971",
                                                                width: "132%"
                                                            });
                                                        }, { once: true });
                                                        anchorScript.before(script);
                                                    }
                                                    function observeForm() {
                                                        if (!('IntersectionObserver' in window)) {
                                                            loadForm();
                                                            return;
                                                        }
                                                        const observer = new IntersectionObserver(entries => {
                                                            if (!entries.some(entry => entry.isIntersecting)) return;
                                                            observer.disconnect();
                                                            loadForm();
                                                        }, { rootMargin: '350px 0px' });
                                                        observer.observe(container);
                                                    }
                                                    if (document.readyState === 'complete') {
                                                        observeForm();
                                                    } else {
                                                        window.addEventListener('load', observeForm, { once: true });
                                                    }
                                                })();
                                            