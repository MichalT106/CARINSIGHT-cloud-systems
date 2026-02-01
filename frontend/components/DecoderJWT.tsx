// Decoder.tsx – komponent alebo utility funkcia na dekódovanie Cognito tokenu
import { Text } from "react-native";
import React from "react";

// Typ JWT tokenu z Cognita
export type CognitoIdToken = {
  email: string;
  sub: string;
  exp: number;
  iat: number;
  [key: string]: any;
};

// Funkcia na dekódovanie tokenu a ziskanie emailu / username
export const decodeUsernameFromToken = (token: string): string  => {
  try {
    const payload = token.split(".")[1];
    if (!payload) return "Undefined";

    const base64 = payload.replace(/-/g, "+").replace(/_/g, "/");
    const json = decodeURIComponent(
      atob(base64)
        .split("")
        .map((c) => "%" + c.charCodeAt(0).toString(16).padStart(2, "0"))
        .join("")
    );

    const decoded = JSON.parse(json);
    const email = decoded.email;
    return email ? email.split("@")[0] : "Undefined";
  } catch (err) {
    console.error("Manual JWT decoding failed", err);
    return "Undefined";
  }
};

export const decodeEmailFromToken = (token: string): string => {
  try {
    const payload = token.split(".")[1];
    if (!payload) return "Undefined";

    // Správne dekódujeme base64 a správne dekódovanie URL
    const base64 = payload.replace(/-/g, "+").replace(/_/g, "/");
    const json = decodeURIComponent(
      atob(base64)
        .split("")
        .map((c) => "%" + c.charCodeAt(0).toString(16).padStart(2, "0"))
        .join("")
    );

    const decoded = JSON.parse(json);
    const email = decoded.email;
    return email ? email : "Undefined"; // Vráti celý e-mail, nie len časť pred '@'
  } catch (err) {
    console.error("Manual JWT decoding failed", err);
    return "Undefined";
  }
};