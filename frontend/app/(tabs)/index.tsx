import { Link } from 'expo-router';
import { useEffect } from 'react';
import { Text, View, TextInput, Alert,Animated } from 'react-native';
import { Pressable } from 'react-native-gesture-handler';
import { Svg, Path } from 'react-native-svg';
import { useState } from "react";
import axios from "axios";
import { useRouter } from "expo-router";
import { GestureHandlerRootView } from 'react-native-gesture-handler';  
import { MaterialCommunityIcons } from '@expo/vector-icons';
import { useAuth } from '../AuthContext';
import LottieView from 'lottie-react-native';
import HmacSHA256 from "crypto-js/hmac-sha256";
import Base64 from "crypto-js/enc-base64";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { decodeUsernameFromToken,decodeEmailFromToken } from '@/components/DecoderJWT';
import Constants from 'expo-constants';



import * as Notifications from 'expo-notifications';
import * as Device from 'expo-device';
import { Platform } from 'react-native';
import { push } from 'expo-router/build/global-state/routing';


Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert:    true,
    shouldPlaySound:    true,
    shouldSetBadge:     false,
  }),
});

async function registerForPushNotificationsAsync() {
  let token = null;

  if (!Device.isDevice) {
    alert('Must use physical device for Push Notifications');
    return null;
  }

  // 1. Kontrola a žiadosť o povolenia
  const { status: existingStatus } = await Notifications.getPermissionsAsync();
  let finalStatus = existingStatus;
  if (existingStatus !== 'granted') {
    const { status } = await Notifications.requestPermissionsAsync();
    finalStatus = status;
  }
  if (finalStatus !== 'granted') {
    alert('Failed to get push token for push notification!');
    return null;
  }

  // 2. Získanie natívneho tokenu (FCM / APNs)
  const tokenResponse = await Notifications.getDevicePushTokenAsync();
  token = tokenResponse.data;
  console.log('Native push token:', token);

  // 3. Android channel pre Oreo+
  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync('default', {
      name: 'default',
      importance: Notifications.AndroidImportance.MAX,
      vibrationPattern: [0, 250, 250, 250],
      lightColor: '#FF231F7C',
    });
  }

  return token;
}

const sendPushTokenToBackend = async (pushToken: any, loginToken: any) => {
  const data = {
    device_token: pushToken,
    platform: Platform.OS  // automaticky nastaví 'ios' alebo 'android'
  };

  console.log("Posielam token na backend:", data);
  console.log("Login token:", loginToken);
  try {
    await axios.post(`https://9eujaktf42.execute-api.eu-central-1.amazonaws.com/savetoken`, 
      data, 
      {
        headers: {
          'Authorization': `Bearer ${loginToken}`,  // Posielanie JWT tokenu v hlavičke
        },
      }
    );
    console.log("Push token odoslaný na backend");
  } catch (error) {
    console.error("Chyba pri odosielaní tokenu:", error);
  }
};



export default function HomeScreen() {
  const [password,setPassword]=useState("");
  const [username,setUsername]=useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [warning, setWarning] = useState("");
  const [isLogged, setLogged] = useState(false)
  const router = useRouter();
  const { saveToken } = useAuth();
  const clientId = "36mkm04q2n4jqq19rv5ofm81tr"; 
  const clientSecret = "146m6b40ict8pceqog7agi565i6556cnt0lkevkgfakm7um4pk4t";
  const region = "eu-central-1";  


  const [fadeAnim] = useState(new Animated.Value(0));  // For fade-in animation
  const [colorAnim] = useState(new Animated.Value(0)); // For background color animation

  useEffect(() => {
    const notificationListener = Notifications.addNotificationReceivedListener((notification) => {
      console.log('Notification received:', notification);
    });
    return () => {
      Notifications.removeNotificationSubscription(notificationListener);
    };
  }, []);

  useEffect(() => {
    // Fade-in animation for the text and SVG
    Animated.timing(fadeAnim, {
      toValue: 1,
      duration: 2000,
      useNativeDriver: true,
    }).start();

    // Background color animation
    Animated.timing(colorAnim, {
      toValue: 1,
      duration: 3000,
      useNativeDriver: false,
    }).start();
  }, []);

  // Volanie funkcie na získanie push tokenu
  useEffect(() => {
    const notificationListener = Notifications.addNotificationReceivedListener((notification) => {
      console.log('Notification received:', notification);
    });
  
    return () => {
      Notifications.removeNotificationSubscription(notificationListener);
    };
  }, []);
  
  const getSecretHash = (username) => {
    const message = username + clientId;
    const hmac = HmacSHA256(message, clientSecret);
    return Base64.stringify(hmac);
  };

  const sendLogin = async () => {
    console.log("🔐 Starting login...");
  
    setWarning("");
  
    if (!username || !password) {
      setWarning("All fields are required!");
      return;
    }
  
    try {
      console.log("username", username);
      console.log("password", password);
      console.log("secretHash", getSecretHash(username));
      const response = await axios.post(
        `https://cognito-idp.${region}.amazonaws.com/`,
        {
          AuthFlow: "USER_PASSWORD_AUTH",
          ClientId: clientId,
          AuthParameters: {
            USERNAME: username,
            PASSWORD: password,
            SECRET_HASH: getSecretHash(username),
          },
        },
        {
          headers: {
            "Content-Type": "application/x-amz-json-1.1",
            "X-Amz-Target": "AWSCognitoIdentityProviderService.InitiateAuth",
          },
        }
      );

      
  
      const tokens = response.data.AuthenticationResult;
      const AccessToken = tokens.AccessToken;
      const IdToken = tokens.IdToken;

      console.log("✅ Login success:");
  
      // 🔐 Uloženie tokenu,username a emailu (napr. pre ďalšie API volania)
      await AsyncStorage.setItem("authToken",AccessToken );
      await AsyncStorage.setItem("username", decodeUsernameFromToken(IdToken) );
      await AsyncStorage.setItem("email", decodeEmailFromToken(IdToken) );
      
      await registerForPushNotificationsAsync().then((token) => {
        sendPushTokenToBackend(token, AccessToken);
        console.log('Expo push token:', token);
      });


      // try {
    
      //   const response = await axios.post(
      //     'https://9eujaktf42.execute-api.eu-central-1.amazonaws.com/savetoken',
      //     {
      //       device_token: 'skuska',  // Toto by malo byť získané z expo push tokenu
      //       platform: 'android',  // Alebo 'ios'
      //     },
      //     {
      //       headers: {
      //         Authorization: `Bearer ${AccessToken}`,  // Authorization hlavička s Bearer tokenom
      //         'Content-Type': 'application/json', // Určujeme Content-Type
      //       },
      //     }
      //   );
    
      //   console.log('Device token saved successfully:', response.data);
      // } catch (error) {
      //   console.error('Error saving device token:', error);
      // }
  
      // 🚀 Zobrazenie úspechu + redirect
      setLogged(true);
      setTimeout(() => {
        setLogged(false);
        router.push("/Cars"); // alebo napr. `navigation.navigate("Cars")`
      }, 3000);
  
    } catch (error) {
      const status = error.response?.status;
      if (status === 400 || status === 401) {
        setWarning("Invalid email or password."); 
      } else {
        setWarning("An unexpected error occurred. Try again later.");
      }
      console.log("❌ Login error:", error.response?.data || error.message);
    }
  };

    
  const toggleShowPassword = () => {
    setShowPassword(!showPassword);
  };

  let output = <View></View>;

  if(!isLogged){
    output=(
      <GestureHandlerRootView style={{ flex: 1 }}>
        <View className=" min-h-screen flex flex-col items-center justify-center bg-black gap-6">
          <Svg width="172" height="110" viewBox="0 0 172 110" fill="none">
            <Path
              d="M159.46 38.6931V39.1931H159.96H171.5V106.164H80.8748V90.8536V90.3536H80.3748H36.0693H35.5269L35.571 90.8942C35.5881 91.1045 35.6033 91.3021 35.6033 91.4958V102.945C35.6033 106.555 32.6176 109.5 28.9199 109.5H20.0045C16.3068 109.5 13.3212 106.555 13.3212 102.945V91.4958C13.3212 90.476 13.5648 89.5163 13.9841 88.6539L14.1912 88.2279L13.777 87.9981C7.13583 84.314 2.54633 76.6903 2.54633 67.8462C2.54633 60.5172 5.69428 54.0291 10.5541 49.9241L11.5983 49.0421H10.2315H5.21342C2.6026 49.0421 0.5 46.9643 0.5 44.422C0.5 41.8786 2.60367 39.7934 5.21342 39.7934H16.328C16.3975 39.7934 16.4469 39.8011 16.5205 39.8126C16.571 39.8204 16.6329 39.8301 16.7206 39.8402L17.1502 39.8899L17.2613 39.4719C19.2675 31.919 25.1318 19.9491 42.4556 16.2858H95.9131H96.2081L96.3507 16.0276C101.441 6.8168 111.681 0.5 123.509 0.5H128.866C145.788 0.5 159.46 13.405 159.46 29.2617V38.6931ZM92.4149 39.1931H92.9149V38.6931V29.2617C92.9149 26.5595 93.315 23.9477 94.057 21.475L94.2502 20.8313H93.5781H46.4197H46.3702L46.3218 20.8409C36.3921 22.8235 30.6707 27.7551 27.388 32.7381C24.1154 37.7057 23.2857 42.6933 23.0733 44.7885L23.0175 45.3389H23.5707H80.3748H80.8748V44.8389V39.1931H92.4149ZM106.443 25.0516L105.932 24.7325L105.713 25.2936C104.578 28.1951 103.955 31.3757 103.955 34.7237V39.085V39.585H104.455H116.894H117.592L117.368 38.9243C115.889 34.5692 112.816 29.0312 106.443 25.0516ZM139.004 96.9241H139.684L139.482 96.2753L132.882 75.1017C137.199 72.7741 140.141 68.2722 140.141 63.0763C140.141 55.4867 133.889 49.359 126.183 49.359C118.495 49.359 112.234 55.4867 112.234 63.0763C112.234 68.2723 115.176 72.7744 119.502 75.1019L112.893 96.2751L112.691 96.9241H113.37H139.004ZM147.92 39.585H148.42V39.085V34.7237C148.42 21.4291 138.513 10.5826 126.183 10.5826C119.365 10.5826 113.273 13.9189 109.206 19.1567L108.844 19.6227L109.363 19.9032C118.907 25.0615 122.819 33.3671 124.419 39.2169L124.519 39.585H124.901H147.92Z"
              fill="#400000"
              stroke="white"
            />
          </Svg>
          <View className='bg-[#400000] px-4 py-2 border-rounded  border-2 border-gray-300 rounded-xl'>
            <Text className="text-4xl text-white font-bold font-mono">
              CarInsight
            </Text>
          </View>
    
          <View className="bg-[#400000] w-[95%] mx-auto border-4 border-gray-300 flex flex-col items-center py-2 rounded-xl mt-10">
            <Text className="text-2xl text-white font-bold font-inria">LOGIN</Text>
            <View className="flex flex-col w-[90%] gap-1 py-1">
              <Text className="text-white text-xl">Username</Text>
              <TextInput
                className="bg-[#290000] w-full h-10 rounded-xl border-2 border-black-300 text-white placeholder:text-gray-400 px-2 py-2"
                placeholder="Username"
                value={username}
                onChangeText={setUsername}
              />
              <Text className="text-white text-xl">Password</Text>
              <View className="relative w-full mb-2">
                <TextInput
                  className="bg-[#290000] w-full h-10 rounded-xl border-2 border-black-300 text-white placeholder:text-gray-400 px-2 py-2"
                  placeholder="Password"
                  value={password}
                  onChangeText={setPassword}
                  secureTextEntry={!showPassword}
                />
                <MaterialCommunityIcons
                  name={showPassword ? 'eye-off' : 'eye'}
                  size={24}
                  color="#aaa"
                  onPress={toggleShowPassword}
                  className="absolute right-3 top-2"
                />
              </View>
    
              {warning && (
                <Text className="text-center text-white my-2 text-lg underline decoration-red-400 underline-offset-4">
                  {warning}
                </Text>
              )}
    
    
              <View className="w-full h-4 relative">
                <Text className="absolute right-0 text-white">
                  Don't have account?{" "}
                  <Link href={"/register"} className="underline">
                    Register
                  </Link>
                </Text>
              </View>
    
            </View>
          </View>
            <View
              className='bg-[#400000] w-40 border-rounded py-2 border-2 border-gray-300 rounded-lg'
            >
              <Pressable
                onPress={sendLogin}
              >
                <Text className='text-white text-xl  w-full text-center'>
                  Login
                </Text>
              </Pressable>
            </View>
        </View>
        </GestureHandlerRootView>
    );
  }else{
    output=(
      <Animated.View style={{ flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: 'black' }}>
      <LottieView
        source={require('../../assets/images/Animation.json')} // Add your Lottie animation
        autoPlay
        loop
        style={{ position: 'absolute', top: '20%', width: 300, height: 300 }}
      />
      
      <Animated.View style={{ opacity: fadeAnim }}>
        <Text className="text-white text-4xl font-bold tracking-wide text-center mt-6">
          LOADING ...
        </Text>
        <Text className="text-white text-lg mt-4 text-center px-6">
          Service your car like it's a family member because it gets you where you need to go.
        </Text>
      </Animated.View>
    </Animated.View>
    );
  }
  return output;
}
