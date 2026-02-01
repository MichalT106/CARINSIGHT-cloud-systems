import { View, Text, Image, ScrollView,Alert,ActivityIndicator } from 'react-native';
import { SafeAreaView, SafeAreaProvider } from 'react-native-safe-area-context';
import { Navbar } from '@/components/Navbar';
import { Svg, Path } from 'react-native-svg';
import { useRouter } from 'expo-router';
import axios from 'axios';
import { useEffect, useState } from 'react';
import LottieView from 'lottie-react-native';
import { GATEWAY_API_BASE_URL } from '@/constants/Config';
import { getToken} from '../AuthContext';
import AsyncStorage from '@react-native-async-storage/async-storage';

const DetailCard = (props : any) => {
    return (
        <View
            className='bg-white flex flex-row rounded justify-between px-4 h-10'
        >
            <Text className='text-2xl font-bold my-auto'>{props.Key}</Text>
            <Text className='text-l text-gray-500 my-auto'>{props.Value}</Text>
        </View>
    )
}

const getUsername = async () => {
    try {
      const username = await AsyncStorage.getItem("username");
      if (username) {
        console.log("Stored username:", username);
        return username;
      } else {
        console.log("No username found");
        return null;
      }
    } catch (error) {
      console.error("Error reading username from AsyncStorage", error);
      return null;
    }
  };

const getEmail = async () => {
    try {
      const email = await AsyncStorage.getItem("email");
      if (email) {
        console.log("Stored email:", email);
        return email;
      } else {
        console.log("No email found");
        return null;
      }
    } catch (error) {
      console.error("Error reading email from AsyncStorage", error);
      return null;
    }
  };

  

export default function ProfileSection() {
    const [token, setToken] = useState<string | null>(null);
    const [user, setUser] = useState<string | null>(null);
    const [email, setEmail] = useState<string | null>(null);
    const [totalCars, setTotalCars] = useState(0);
    const [loading, setLoading] = useState(false);

    

      useEffect(() => {
        const fetchUser = async () => { 
            const user = await getUsername();
            console.log("Stored username:", user); // Výpis username do konzoly
            if (user) setUser(user);
        };
        fetchUser(); 
        const fetchEmail = async () => { 
            const email = await getEmail();
            console.log("Stored email:", email); // Výpis username do konzoly
            if (email) setEmail(email);
        };
        fetchEmail(); 
        setLoading(false); // Nastavenie loading na false po načítaní tokenu a používateľa
      }, []);
    
      useEffect(() => {
        const fetchToken = async () => {
          const storedToken = await getToken();
          console.log("Stored token:", storedToken); // Výpis tokenu do konzoly
          setToken(storedToken);
        };
        fetchToken();
      }, []); // Te
      useEffect(() => {
        if (token) {
          fetchCountOfCars(); // Teraz sa zavolá fetchCountOfCars až po získaní tokenu
        }
      }, [token]);

    const fetchCountOfCars = async () => {
        try { 
          setLoading(true); 
          const response = await axios.get(`${GATEWAY_API_BASE_URL}/cars`, {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          });
            
          console.log("Fetched cars:", response.data.length);

          if (Array.isArray(response.data)) {
            setTotalCars(response.data.length);
          } else {
            console.warn("Unexpected response format when counting cars.");
            setTotalCars(0);
          }
        } catch (error) {
          console.error("Error fetching count of cars:", error);
          Alert.alert("Error", "Unable to fetch count of cars. Please try again later.");
        } finally {
          setLoading(false);
        }
      };

    

    // Ak sú údaje ešte nenačítané, zobraz loader
    if (loading || !user) {
        return (
        <View className="flex-1 justify-center items-center">
            <ActivityIndicator size="large" color="#ffffff" />
            <Text className="text-white mt-4">Loading...</Text>
        </View>
        );
    }

    return (
      <SafeAreaProvider>
          <SafeAreaView>
              <ScrollView className='min-h-screen bg-black'>
                  <Navbar current={0} title={"PROFILE"} />
                  <View className='h-30 -z-10 resize w-20 h-20 mx-auto my-8' />
                  <View className="items-center mb-[30px]">
                      <LottieView
                          source={require('../../assets/images/profileAnimation.json')} // Add your Lottie animation
                          loop={true}
                          autoPlay
                          style={{  width: 100, height: 100 }}
                      />
                  </View>
                      
                  <View className='bg-[#400000] border-4 rounded-xl border-gray-300 flex flex-col gap-4 my-auto px-6 py-6 mx-4'>
                        <DetailCard Key={"Name"} Value={user}/>
                        <DetailCard Key={"Email"} Value={email}/>
                        <DetailCard Key={"Cars"} Value={totalCars}/>
                    </View>
                </ScrollView>
            </SafeAreaView> 
        </SafeAreaProvider>
  )
}