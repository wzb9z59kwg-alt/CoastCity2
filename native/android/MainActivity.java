package com.caventra.city;
import android.app.Activity;
import android.os.Bundle;
import android.webkit.*;
import android.view.View;
import android.graphics.Color;
import android.net.Uri;
public final class MainActivity extends Activity {
 private WebView game;
 private static final String ORIGIN="caventra-coast-iv.onrender.com";
 @Override public void onCreate(Bundle b){super.onCreate(b);
  game=new WebView(this);game.setBackgroundColor(Color.rgb(18,25,36));setContentView(game);
  WebSettings s=game.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setCacheMode(WebSettings.LOAD_DEFAULT);s.setMediaPlaybackRequiresUserGesture(true);
  CookieManager.getInstance().setAcceptCookie(true);
  game.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){Uri u=r.getUrl();return !"https".equals(u.getScheme())||!ORIGIN.equals(u.getHost());}});
  game.setWebChromeClient(new WebChromeClient());game.loadUrl("https://"+ORIGIN+"/?app=1");immersive();
 }
 private void immersive(){getWindow().getDecorView().setSystemUiVisibility(5894);}
 @Override public void onWindowFocusChanged(boolean f){super.onWindowFocusChanged(f);if(f)immersive();}
 @Override protected void onPause(){super.onPause();if(game!=null){game.evaluateJavascript("document.dispatchEvent(new Event('visibilitychange'));window.dispatchEvent(new Event('pagehide'))",null);CookieManager.getInstance().flush();game.onPause();}}
 @Override protected void onResume(){super.onResume();if(game!=null)game.onResume();}
 @Override public void onBackPressed(){if(game!=null&&game.canGoBack())game.goBack();else super.onBackPressed();}
}